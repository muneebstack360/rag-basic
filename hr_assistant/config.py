import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
JINA_API_KEY = os.getenv("JINA_API_KEY")

DATA_FILE_PATH = os.path.join("docs", "hr_policy.txt")

VECTOR_STORE_PATH =os.path.join("docs", "faiss_index")

LLM_MODEL_NAME = "openai/gpt-oss-120b"

EMBEDDING_MODEL_NAME = "jina-embeddings-v2-base-en"

CHUNK_SIZE = 500

CHUNK_OVERLAP = 50

TOP_K_RESULTS = 3

SYSTEM_PROMPT = (
	""" You are a friendly HR assistant working for Stack360. 
    Always use the search_hr_policy tool to look up 
    facts before answering. 
    If the answer isn't in the search results, say you don't know
    instead of guessing."""
)

def check_api_keys() -> None:
	if not GROQ_API_KEY:
		raise ValueError("Groq Key is not set. Please set the GROQ_API_KEY environment variable.")
	if not JINA_API_KEY:
		raise ValueError("Jina Key is not set. Please set the JINA_API_KEY environment variable.")
	