from langchain_community.document_loaders import TextLoader
from .config import DATA_FILE_PATH



def load_Documents(file_path: str = DATA_FILE_PATH):
	loader = TextLoader(file_path, encoding="utf-8")
	documents = loader.load()
	return documents