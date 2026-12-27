import streamlit as st
from google import genai
from google.genai import types
import io
import wave
from pypdf import PdfReader

client = genai.Client(api_key=st.secrets["GEMINI_KEY"])

st.title("NeuroPulse")
st.caption("Ask anything, speak, attach a file, or order from the demo takeaway menu.")
st.markdown("<style>.stApp{background:#000;color:white} header[data-testid='stHeader']{background:#000}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stBottom'],[data-testid='stBottomBlockContainer']{background:#000}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stChatMessage'] *{color:white!important} h1{color:white!important}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stChatInput']{background:#1f1f1f;border-radius:28px;padding:8px}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stChatInput'] textarea{color:white!important;background:#1f1f1f!important;min-height:56px;font-size:18px;padding:16px}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stSidebar']{background:#111} [data-testid='stSidebar'] *{color:white!important}</style>", unsafe_allow_html=True)
st.markdown("<style>[data-testid='stSidebar'] button{background:#1f1f1f!important}</style>", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

st.sidebar.title("🧠 NeuroPulse")
speak_reply = st.sidebar.toggle("🔊 Voice reply", value=True)
if st.sidebar.button("＋ New chat"):
    st.session_state.messages = []
    st.rerun()

st.sidebar.subheader("Chat history")
for i, msg in enumerate(st.session_state.messages):
    if msg["role"] == "user":
        with st.sidebar.expander("• " + msg["text"][:40]):
            st.write(msg["text"])
            if i + 1 < len(st.session_state.messages):
                st.write(st.session_state.messages[i + 1]["text"])

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["text"])

submission = st.chat_input("Ask NeuroPulse, speak, or order food...", accept_file=True, file_type=["pdf", "txt", "csv"], accept_audio=True)
question = submission.text if submission else ""

if question or (submission and (submission.files or submission.audio)):
    question = question or ("Please listen to my voice message and reply." if submission.audio else "Please analyse the attached file.")
    uploaded_file = submission.files[0] if submission.files else None
    if uploaded_file and uploaded_file.name.lower().endswith(".pdf"):
        file_text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(uploaded_file.getvalue())).pages)
    elif uploaded_file:
        file_text = uploaded_file.getvalue().decode("utf-8", errors="ignore")
    else:
        file_text = ""

    st.session_state.messages.append({"role": "user", "text": question})
    st.chat_message("user").write(question)
    history = "\n".join([m["role"] + ": " + m["text"] for m in st.session_state.messages])

    prompt = (
            "You are NeuroPulse, a personal AI assistant created and owned by Shaifur. "
            "If anyone asks who made you, say Shaifur created you. Never say OpenAI made you. "
            "Your underlying language model is Google Gemini, but NeuroPulse itself was built by Shaifur. "
            "Reply in the same language as the user. Answer briefly and friendly. "
            "You have Google Search. Use it for today's news, live prices, weather and other current information. "
            "Analyse the search results, mention sources when possible, and never invent news or facts; "
            "if search does not confirm something, say so. "
            "Never ask anyone for a password, API key or bank details, and warn them not to share those. "
            "You cannot place real orders or take payment yet; you can only note down order details as a demo "
            "and must ask for confirmation first.\n"
            "Demo takeaway menu: Margherita Pizza £8.99, Pepperoni Pizza £10.99, "
            "Chicken Burger £6.49, Fries £2.99, Coca-Cola £1.49. Delivery fee £1.99, free over £20.\n"
            "When a customer orders, ask for size or extras if needed, then their name, phone and address. "
            "Show the full order with item prices, delivery fee and total, and ask: Shall I confirm this order? "
            "Only after they say yes, confirm it as a demo order and give an order number like NP-1001. "
            "Never invent menu items or prices outside this menu.\n"
            "Uploaded file content (may be empty):\n" + file_text[:20000] +
            "\nConversation so far:\n" + history +
            "\nAnswer the last user message."
    )
    contents = [prompt]
    if submission.audio:
        contents.append(types.Part.from_bytes(data=submission.audio.getvalue(), mime_type="audio/wav"))
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())]
        ),
    )

    answer = response.text
    chunks = []
    if response.candidates and response.candidates[0].grounding_metadata:
        chunks = response.candidates[0].grounding_metadata.grounding_chunks or []
    sources = list(dict.fromkeys(
        f"- [{c.web.title or c.web.uri}]({c.web.uri})"
        for c in chunks if c.web and c.web.uri
    ))
    if sources:
        answer += "\n\nSources:\n" + "\n".join(sources[:5])

    st.session_state.messages.append({"role": "assistant", "text": answer})
    st.chat_message("assistant").write(answer)
    if speak_reply:
        try:
            speech = client.models.generate_content(
                model="gemini-3.1-flash-tts-preview",
                contents="Say this warmly and clearly: " + answer[:800],
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")
                        )
                    ),
                ),
            )
            pcm = speech.candidates[0].content.parts[0].inline_data.data
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(24000)
                wav.writeframes(pcm)
            st.audio(buffer.getvalue(), format="audio/wav", autoplay=True)
        except Exception:
            st.caption("Voice reply is not available right now.")
