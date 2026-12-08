from langchain_google_genai import ChatGoogleGenerativeAI
from .config import LLM_MODEL_NAME


def get_llm_model():
	return ChatGoogleGenerativeAI(model = LLM_MODEL_NAME,temperature = 0)
