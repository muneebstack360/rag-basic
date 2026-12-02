from langchain_groq import ChatGroq
from .config import LLM_MODEL_NAME


def get_llm_model():
	return ChatGroq(model = LLM_MODEL_NAME,temperature = 0)
