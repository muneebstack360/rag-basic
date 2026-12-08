from uuid import UUID, uuid4

import streamlit as st
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage

from hadiths_assistant.config import CHAT_HISTORY_DB_PATH
from hadiths_assistant.pipeline import ask, build_hadiths_assistant


st.set_page_config(page_title="Hadiths Assistant", page_icon="🤖")
st.title("🤖 Hadiths Assistant")
st.caption("Ask me anything about the Islamic Hadiths (Sahih Muslim & Sahih Bukhari).")

conversation_id = st.query_params.get("conversation_id")
try:
    conversation_id = str(UUID(conversation_id)) if conversation_id else str(uuid4())
except ValueError:
    conversation_id = str(uuid4())
st.query_params["conversation_id"] = conversation_id


@st.cache_resource(show_spinner="Setting up the assistant (only happens once)...")
def get_assistant():
    return build_hadiths_assistant()


@st.cache_resource
def get_chat_history(session_id: str) -> SQLChatMessageHistory:
    return SQLChatMessageHistory(
        session_id=session_id,
        connection=f"sqlite:///{CHAT_HISTORY_DB_PATH.as_posix()}",
    )


assistant = get_assistant()
chat_history = get_chat_history(conversation_id)

if st.sidebar.button("Start new conversation"):
    st.query_params["conversation_id"] = str(uuid4())
    st.rerun()

# Load durable messages from SQLite for this URL's conversation.
messages = chat_history.messages
for message in messages:
    role = "user" if isinstance(message, HumanMessage) else "assistant"
    with st.chat_message(role):
        st.markdown(message.content)

# Get a new question from the user
question = st.chat_input("Ask a question about Islamic Hadiths...")

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = ask(assistant, question, chat_history=messages)
        st.markdown(answer)
    chat_history.add_messages(
        [HumanMessage(content=question), AIMessage(content=answer)]
    )