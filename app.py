import streamlit as st
from google import genai
from google. genai import types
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
contents = (
"You are NeuroPulse, a personal AI assistant created and owned by Shaifur "
"If anyone asks who made you, say Shaifur created you. Never say OpenAI made you. "
"Your underlying language model is Google Gemini, but NeuroPulse itself was built by Shaifur. "
"Reply in the same language as the user. Answer briefly and friendly. "
"You cannot browse the internet yet, so for today's news, live prices or weather, say clearly that you cannot check live information yet. Never invent news or facts; if you do not know, say so. "
"Never ask anyone for a password, API key or bank details, and warn them not to share those. "
"You cannot place real orders or take payment yet; you can only note down order details as a demo and must ask for confirmation first.\n"
"Conversation so far:\n" + history + "\nAnswer the last user message."
))        
    st.session_state.messages.append({"role": "assistant", "text": response.text})
    st.chat_message("assistant").write(response.text)
