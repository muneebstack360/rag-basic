from langchain_community.vectorstores import FAISS # Facebook AI similarity search
from .embeddings import get_embedding_model
from .config import VECTOR_STORE_PATH, TOP_K_RESULTS
import os

def create_vector_store(chunks):
	embedding_model = get_embedding_model()
	return FAISS.from_documents(chunks, embedding_model)


def save_vector_store(vector_store):
	vector_store.save_local(VECTOR_STORE_PATH)


def load_vector_store():
	embedding_model = get_embedding_model()
	return FAISS.load_local(VECTOR_STORE_PATH, embedding_model, allow_dangerous_deserialization=True)


def check_vector_store_exists():
	return os.path.exists(os.path.join(VECTOR_STORE_PATH, "faiss_index"))


def get_retriever_from_vector_store(vector_store):
	return vector_store.as_retriever(search_kwargs={"k": TOP_K_RESULTS})