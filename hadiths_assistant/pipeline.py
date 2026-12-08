
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.retrievers import BaseRetriever

from .document_loader import find_json_files, load_Documents
from .llm import get_llm_model
from .splitter import split_documents_into_chunks
from .vector_store import (
	create_vector_store,
	save_vector_store,
	load_vector_store,
	check_vector_store_exists,
	get_retriever_from_vector_store
)
from .config import (
	CHUNK_OVERLAP,
	CHUNK_SIZE,
	DATA_FILE_PATH,
	EMBEDDING_MODEL_NAME,
	MAX_HISTORY_MESSAGES,
	MAX_CHUNKS_PER_HADITH,
	SYSTEM_PROMPT,
	VECTOR_STORE_PATH,
	check_api_keys,
)


@dataclass
class HadithAssistant:
	llm: BaseChatModel
	retriever: BaseRetriever


def _build_index_manifest(file_path: str) -> dict:
	sources = {}
	for json_path in find_json_files(file_path):
		digest = hashlib.sha256()
		with json_path.open("rb") as source_file:
			for block in iter(lambda: source_file.read(1024 * 1024), b""):
				digest.update(block)
		sources[str(json_path.resolve())] = digest.hexdigest()
	return {
		"sources": sources,
		"embedding_model": EMBEDDING_MODEL_NAME,
		"chunk_size": CHUNK_SIZE,
		"chunk_overlap": CHUNK_OVERLAP,
	}


def _manifest_path() -> Path:
	return Path(VECTOR_STORE_PATH) / "index_manifest.json"


def _load_index_manifest() -> dict | None:
	try:
		with _manifest_path().open("r", encoding="utf-8") as manifest_file:
			manifest = json.load(manifest_file)
	except FileNotFoundError:
		return None
	except json.JSONDecodeError as error:
		print(f"Saved index manifest is invalid; rebuilding the index: {error}")
		return None
	return manifest if isinstance(manifest, dict) else None


def _save_index_manifest(manifest: dict) -> None:
	manifest_path = _manifest_path()
	manifest_path.parent.mkdir(parents=True, exist_ok=True)
	with manifest_path.open("w", encoding="utf-8") as manifest_file:
		json.dump(manifest, manifest_file, indent=2)


def _same_index_settings(previous: dict, current: dict) -> bool:
	settings = ("embedding_model", "chunk_size", "chunk_overlap")
	return all(previous.get(key) == current.get(key) for key in settings)


def _remove_source_documents(vector_store, source_paths: set[str]) -> None:
	document_ids = []
	for document_id in vector_store.index_to_docstore_id.values():
		document = vector_store.docstore.search(document_id)
		if (
			not isinstance(document, str)
			and document.metadata.get("source") in source_paths
		):
			document_ids.append(document_id)
	if document_ids and vector_store.delete(ids=document_ids) is False:
		raise RuntimeError("Could not remove stale Hadith documents from the index.")


def build_vector_store_for_document(file_path: str = DATA_FILE_PATH):
	manifest = _build_index_manifest(file_path)
	if check_vector_store_exists():
		previous_manifest = _load_index_manifest()
		if previous_manifest == manifest:
			print("Hadith index is up to date. Loading saved index...")
			return load_vector_store()

		if (
			previous_manifest is not None
			and _same_index_settings(previous_manifest, manifest)
			and isinstance(previous_manifest.get("sources"), dict)
		):
			previous_sources = previous_manifest["sources"]
			current_sources = manifest["sources"]
			unchanged_sources = {
				path
				for path, digest in current_sources.items()
				if previous_sources.get(path) == digest
			}
			if unchanged_sources:
				changed_sources = {
					path
					for path, digest in current_sources.items()
					if previous_sources.get(path) != digest
				}
				removed_sources = set(previous_sources) - set(current_sources)
				vector_store = load_vector_store()
				_remove_source_documents(
					vector_store, changed_sources | removed_sources
				)
				for source_path in sorted(changed_sources):
					source_documents = load_Documents(source_path)
					source_chunks = split_documents_into_chunks(source_documents)
					print(
						f"Updating {Path(source_path).name}: "
						f"{len(source_documents)} Hadiths, {len(source_chunks)} chunks."
					)
					vector_store.merge_from(create_vector_store(source_chunks))
				save_vector_store(vector_store)
				_save_index_manifest(manifest)
				print("Updated the index without re-embedding unchanged collections.")
				return vector_store

	print("Hadith sources changed or index is missing. Creating the index...")
	documents = load_Documents(file_path)
	chunks = split_documents_into_chunks(documents)
	print(f"Loaded {len(documents)} Hadiths; created {len(chunks)} chunks.")

	vector_store = create_vector_store(chunks)
	save_vector_store(vector_store)
	_save_index_manifest(manifest)
	return vector_store


def build_hadiths_assistant(file_path: str = DATA_FILE_PATH) -> HadithAssistant:
	check_api_keys()
	vector_store = build_vector_store_for_document(file_path)
	retriever = get_retriever_from_vector_store(vector_store)
	return HadithAssistant(llm=get_llm_model(), retriever=retriever)


def _make_standalone_query(
	assistant: HadithAssistant,
	question: str,
	chat_history: list[BaseMessage],
) -> str:
	if not chat_history:
		return question

	response = assistant.llm.invoke(
		[
			SystemMessage(
				content=(
					"Rewrite the latest user question as a standalone search query. "
					"Use the prior conversation only to resolve references such as "
					'they, it, that narration, or "what about this one". Keep the '
					"meaning unchanged. Return only the rewritten query; do not answer."
				)
			),
			*chat_history[-MAX_HISTORY_MESSAGES:],
			HumanMessage(content=question),
		]
	)
	return response.text.strip() or question


def ask(
	assistant: HadithAssistant,
	question: str,
	chat_history: list[BaseMessage] | None = None,
) -> str:
	if not question.strip():
		raise ValueError("Question must not be empty.")

	recent_history = (chat_history or [])[-MAX_HISTORY_MESSAGES:]
	search_query = _make_standalone_query(assistant, question, recent_history)
	matching_chunks = assistant.retriever.invoke(search_query)
	context_parts = []
	chunks_per_hadith = {}
	for chunk in matching_chunks:
		metadata = chunk.metadata
		source = metadata.get("source", "Unknown source")
		book = metadata.get("book", Path(source).stem)
		chapter = metadata.get("chapter", "Unknown chapter")
		hadith_number = metadata.get("hadith_number", "Unknown")
		reference = f"{book}, {chapter}, Hadith {hadith_number}"
		count = chunks_per_hadith.get(reference, 0)
		if count >= MAX_CHUNKS_PER_HADITH:
			continue
		chunks_per_hadith[reference] = count + 1
		context_parts.append(f"[Source: {reference}]\n{chunk.page_content}")

	if not context_parts:
		return "I could not find relevant Hadiths in the loaded sources."

	context = "\n\n---\n\n".join(context_parts)
	response = assistant.llm.invoke(
		[
			SystemMessage(content=SYSTEM_PROMPT),
			*recent_history,
			(
				"human",
				f"Current question: {question}\n\n"
				f"Retrieved Hadith excerpts:\n{context}",
			),
		]
	)
	return response.text
