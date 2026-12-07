import streamlit as st

from hadiths_assistant.pipeline import ask, build_hadiths_assistant


st.set_page_config(page_title="Hadiths Assistant", page_icon="🤖")
st.title("🤖 Hadiths Assistant")
st.caption("Ask me anything about the Islamic Hadiths.")


@st.cache_resource(show_spinner="Setting up the assistant (only happens once)...")
def get_assistant():
    return build_hadiths_assistant()


assistant = get_assistant()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Show the past conversation
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Get a new question from the user
question = st.chat_input("Ask a question about Islamic Hadiths...")

if question:
    
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = ask(assistant, question)
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})