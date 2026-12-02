from langchain.tools import tool


def create_search_tool(retriever):

	@tool
	def search_hadiths_policy(question:str)->str:
		"""
		Searches the Hadiths for relevant information based on the user's question.
		"""
		matching_chunks = retriever.invoke(question)
		return "\n\n".join(chunk.page_content for chunk in matching_chunks)
	return search_hadiths_policy
	