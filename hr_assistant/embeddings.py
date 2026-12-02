from langchain_community.embeddings import JinaEmbeddings
from .config import EMBEDDING_MODEL_NAME

def get_embedding_model():
	return JinaEmbeddings(model_name=EMBEDDING_MODEL_NAME)
