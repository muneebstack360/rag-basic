
from .agents import create_hadiths_agent
from .document_loader import load_Documents
from .llm import get_llm_model
from .splitter import split_documents_into_chunks
from .tools import create_search_tool
from .vector_store import (
	create_vector_store,
	save_vector_store,
	load_vector_store,
	check_vector_store_exists,
	get_retriever_from_vector_store
)
from .config import DATA_FILE_PATH, check_api_keys




def build_vector_store_for_document(file_path: str = DATA_FILE_PATH):
	if check_vector_store_exists():
		print("Vector store already exists. Loading existing vector store...")
		return load_vector_store()
	
	print("Vector store does not exist. Creating a new vector store...")
	documents = load_Documents(file_path)

	chunks = split_documents_into_chunks(documents)
	print(f"Number of chunks created: {len(chunks)}")

	vector_store = create_vector_store(chunks)
	save_vector_store(vector_store)
	return vector_store

def build_hadiths_assistant(file_path: str = DATA_FILE_PATH):

	check_api_keys()
	vector_store = build_vector_store_for_document(file_path)
	retriever = get_retriever_from_vector_store(vector_store)
	search_tool = create_search_tool(retriever)

	llm_model = get_llm_model()
	hadiths_agent = create_hadiths_agent(llm_model, search_tool)
	return hadiths_agent

def ask(agent, question: str) -> str:
	
    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    return response["messages"][-1].content
