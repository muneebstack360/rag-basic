import json
from pathlib import Path

from langchain_core.documents import Document

from .config import DATA_FILE_PATH


def find_json_files(file_path: str = DATA_FILE_PATH) -> list[Path]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Hadith data path does not exist: {path}")
    if path.is_file():
        if path.suffix.lower() != ".json":
            raise ValueError(f"Hadith data file must be JSON: {path}")
        return [path]

    files = sorted(path.rglob("*.json"))
    if not files:
        raise FileNotFoundError(f"No JSON files found under Hadith data path: {path}")
    return files


def load_Documents(file_path: str = DATA_FILE_PATH) -> list[Document]:
    documents = []
    for json_path in find_json_files(file_path):
        try:
            with json_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON in Hadith data file {json_path}: {error}"
            ) from error

        if not isinstance(data, dict):
            raise ValueError(
                f"Expected a JSON object at the root of Hadith data file: {json_path}"
            )

        book_title = (
            data.get("metadata", {})
            .get("english", {})
            .get("title", json_path.stem)
        )
        chapters = {
            str(chapter.get("id")): chapter.get("english", "")
            for chapter in data.get("chapters", [])
            if isinstance(chapter, dict) and chapter.get("id") is not None
        }
        hadiths = data.get("hadiths", [])
        if not isinstance(hadiths, list):
            raise ValueError(
                f"Expected 'hadiths' to be a list in Hadith data file: {json_path}"
            )

        for hadith in hadiths:
            if not isinstance(hadith, dict):
                continue
            english = hadith.get("english", {})
            if not isinstance(english, dict):
                continue

            narrator = english.get("narrator", "")
            text = english.get("text", "")
            if not isinstance(narrator, str) or not isinstance(text, str):
                continue
            narrator = narrator.strip()
            text = text.strip()
            if not text:
                continue

            hadith_number = hadith.get("idInBook", hadith.get("id", "Unknown"))
            chapter_name = chapters.get(
                str(hadith.get("chapterId")), "General"
            ) or "General"
            page_content = (
                f"Book: {book_title} | Chapter: {chapter_name} "
                f"| Hadith #{hadith_number}\n"
                f"Narrator: {narrator}\n"
                f"Text: {text}"
            )
            metadata = {
                "source": str(json_path.resolve()),
                "book": book_title,
                "chapter": chapter_name,
                "hadith_number": hadith_number,
                "narrator": narrator,
            }
            documents.append(Document(page_content=page_content, metadata=metadata))

    if not documents:
        raise ValueError(f"No English Hadith text found under: {file_path}")
    return documents
