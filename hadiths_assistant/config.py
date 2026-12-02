import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
JINA_API_KEY = os.getenv("JINA_API_KEY")

DATA_FILE_PATH = os.path.join("docs", "hadiths.txt")

VECTOR_STORE_PATH =os.path.join("docs", "faiss_index")

LLM_MODEL_NAME = "openai/gpt-oss-120b"

EMBEDDING_MODEL_NAME = "jina-embeddings-v2-base-en"

CHUNK_SIZE = 500

CHUNK_OVERLAP = 50

TOP_K_RESULTS = 3

SYSTEM_PROMPT = (
	""" 
	You are a knowledgeable assistant specialized in Islamic Hadiths. 
	Your task is to provide accurate and concise answers to questions related to the Hadiths. 
	Use the provided context from the Hadiths to inform your responses. 
	If the answer is not found in the context, respond with "I don't know." 
	Do not fabricate information. 
	Ensure that your answers are clear, respectful, and relevant to the user's query.
	"""
)

def check_api_keys() -> None:
	if not GROQ_API_KEY:
		raise ValueError("Groq Key is not set. Please set the GROQ_API_KEY environment variable.")
	if not JINA_API_KEY:
		raise ValueError("Jina Key is not set. Please set the JINA_API_KEY environment variable.")
	