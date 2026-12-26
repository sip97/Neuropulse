import streamlit as st
from google import genai

client = genai.Client(api_key=st.secrets["GEMINI_KEY"])

st.title("NeuroPulse")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["text"])

question = st.chat_input("Ask NeuroPulse...")
if question:
    st.session_state.messages.append({"role": "user", "text": question})
    st.chat_message("user").write(question)
    history = "\n".join([m["role"] + ": " + m["text"] for m in st.session_state.messages])
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
                contents="You are NeuroPulse, Shaifur's personal AI assistant. Reply in the same language as the user. Answer briefly.\nConversation so far:\n" + history + "\nAnswer the last user message."    )
    st.session_state.messages.append({"role": "assistant", "text": response.text})
    st.chat_message("assistant").write(response.text)