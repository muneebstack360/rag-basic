from collections import deque
import json
import os
import time

from langchain_community.vectorstores import FAISS  # Facebook AI similarity search

from .config import (
	EMBEDDING_BATCH_SIZE,
	EMBEDDING_TOKEN_BUDGET_PER_MINUTE,
	VECTOR_STORE_PATH,
	RETRIEVAL_FETCH_K,
	TOP_K_RESULTS,
)
from .embeddings import get_embedding_model

CHECKPOINT_EVERY_N_BATCHES = 25


def _embed_batch_with_fallback(batch, embedding_model, max_retries=5):
	"""Embeds a batch safely, splitting oversized batches and retrying transient API errors."""
	for attempt in range(max_retries):
		try:
			return FAISS.from_documents(batch, embedding_model)
		except RuntimeError as e:
			err_msg = str(e)

			# Split batch in half if combined tokens exceed Jina's GPU memory
			if "Input too large" in err_msg and len(batch) > 1:
				mid = len(batch) // 2
				print(
					f"Batch of {len(batch)} chunks too large for GPU memory; "
					f"splitting into {mid} and {len(batch) - mid}..."
				)
				left_store = _embed_batch_with_fallback(
					batch[:mid], embedding_model, max_retries
				)
				right_store = _embed_batch_with_fallback(
					batch[mid:], embedding_model, max_retries
				)
				left_store.merge_from(right_store)
				return left_store

			# Retry temporary API/server hiccups (503, 429, etc.)
			if any(
				code in err_msg
				for code in ("503", "429", "SERVICE_UNAVAILABLE", "502", "504")
			):
				wait_time = 2**attempt
				print(
					f"Jina API error ({err_msg[:60]}...). "
					f"Retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})..."
				)
				time.sleep(wait_time)
			else:
				raise

	raise RuntimeError("Failed to embed batch after multiple retries.")


def _load_checkpoint(embedding_model):
	checkpoint_meta = os.path.join(VECTOR_STORE_PATH, "checkpoint.json")
	if check_vector_store_exists() and os.path.isfile(checkpoint_meta):
		with open(checkpoint_meta, "r", encoding="utf-8") as f:
			data = json.load(f)
		next_start = data.get("next_start", 0)
		if next_start > 0:
			print(f"Resuming from saved checkpoint at chunk index {next_start}...")
			store = FAISS.load_local(
				VECTOR_STORE_PATH,
				embedding_model,
				allow_dangerous_deserialization=True,
			)
			return store, next_start
	return None, 0


def _save_checkpoint(vector_store, next_start):
	os.makedirs(VECTOR_STORE_PATH, exist_ok=True)
	vector_store.save_local(VECTOR_STORE_PATH)
	checkpoint_meta = os.path.join(VECTOR_STORE_PATH, "checkpoint.json")
	with open(checkpoint_meta, "w", encoding="utf-8") as f:
		json.dump({"next_start": next_start}, f)


def _clear_checkpoint_meta():
	checkpoint_meta = os.path.join(VECTOR_STORE_PATH, "checkpoint.json")
	if os.path.isfile(checkpoint_meta):
		os.remove(checkpoint_meta)


def create_vector_store(chunks):
	if EMBEDDING_BATCH_SIZE < 1:
		raise ValueError("EMBEDDING_BATCH_SIZE must be greater than zero.")
	if EMBEDDING_TOKEN_BUDGET_PER_MINUTE < 1:
		raise ValueError("EMBEDDING_TOKEN_BUDGET_PER_MINUTE must be greater than zero.")

	embedding_model = get_embedding_model()
	vector_store, resume_start = _load_checkpoint(embedding_model)
	recent_batches = deque()

	total_batches = (len(chunks) + EMBEDDING_BATCH_SIZE - 1) // EMBEDDING_BATCH_SIZE

	for start in range(resume_start, len(chunks), EMBEDDING_BATCH_SIZE):
		batch_number = (start // EMBEDDING_BATCH_SIZE) + 1
		batch = chunks[start : start + EMBEDDING_BATCH_SIZE]
		estimated_tokens = sum(
			max(1, (len(chunk.page_content) + 2) // 3) for chunk in batch
		)
		if estimated_tokens > EMBEDDING_TOKEN_BUDGET_PER_MINUTE:
			raise ValueError(
				"An embedding batch exceeds the configured per-minute token budget. "
				"Reduce EMBEDDING_BATCH_SIZE."
			)

		while True:
			now = time.monotonic()
			while recent_batches and now - recent_batches[0][0] >= 60:
				recent_batches.popleft()

			used_tokens = sum(tokens for _, tokens in recent_batches)
			if used_tokens + estimated_tokens <= EMBEDDING_TOKEN_BUDGET_PER_MINUTE:
				break

			wait_seconds = 60 - (now - recent_batches[0][0])
			print(f"Embedding rate budget reached; waiting {wait_seconds:.1f}s...")
			time.sleep(wait_seconds)

		print(
			f"Embedding batch {batch_number}/{total_batches} "
			f"({len(batch)} Hadith chunks)..."
		)
		batch_store = _embed_batch_with_fallback(batch, embedding_model)
		recent_batches.append((time.monotonic(), estimated_tokens))

		if vector_store is None:
			vector_store = batch_store
		else:
			vector_store.merge_from(batch_store)

		if batch_number % CHECKPOINT_EVERY_N_BATCHES == 0:
			next_start = start + EMBEDDING_BATCH_SIZE
			print(f"Saving checkpoint at batch {batch_number}/{total_batches}...")
			_save_checkpoint(vector_store, next_start)

	if vector_store is None:
		raise ValueError("No Hadith chunks were provided to create the vector store.")

	_clear_checkpoint_meta()
	return vector_store


def save_vector_store(vector_store):
	vector_store.save_local(VECTOR_STORE_PATH)


def load_vector_store():
	embedding_model = get_embedding_model()
	return FAISS.load_local(
		VECTOR_STORE_PATH, embedding_model, allow_dangerous_deserialization=True
	)


def check_vector_store_exists():
	return os.path.isfile(
		os.path.join(VECTOR_STORE_PATH, "index.faiss")
	) and os.path.isfile(os.path.join(VECTOR_STORE_PATH, "index.pkl"))


def get_retriever_from_vector_store(vector_store):
	return vector_store.as_retriever(
		search_type="mmr",
		search_kwargs={
			"k": TOP_K_RESULTS,
			"fetch_k": RETRIEVAL_FETCH_K,
			"lambda_mult": 0.65,
		},
	)
