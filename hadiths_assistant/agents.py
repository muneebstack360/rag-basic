from langchain.agents import create_agent
from .config import SYSTEM_PROMPT

def create_hadiths_agent(llm, tools):

	return create_agent(
		model = llm,
		tools=[tools],
		system_prompt= SYSTEM_PROMPT
	)