import streamlit as st
from google import genai
from google.genai import types
import io
import re
import requests
import asyncio
import edge_tts
from pypdf import PdfReader

from datetime import datetime

st.set_page_config(page_title="NeuroPulse", layout="wide", initial_sidebar_state="expanded")
client = genai.Client(api_key=st.secrets["GEMINI_KEY"])
for key, value in {"messages": [], "speak_reply": True, "screen": "Home"}.items():
    if key not in st.session_state:
        st.session_state[key] = value

st.markdown("""
<style>
.stApp, [data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div {background:#000!important;color:#fff!important}
[data-testid="stSidebar"] {background:#171717!important}
[data-testid="stSidebar"] *, [data-testid="stChatMessage"] * {color:#fff!important}
.block-container {max-width:850px;padding-top:6rem;padding-bottom:8rem}
.stButton button {background:#202020!important;color:#fff!important;border:1px solid #333!important;border-radius:28px!important;min-height:44px}
[data-testid="stChatInput"] {background:#202020!important;border:1px solid #444!important;border-radius:32px!important;padding:5px}
[data-testid="stChatInput"] textarea {color:white!important;background:transparent!important}
[data-testid="stChatInput"] textarea::placeholder {color:#aaa!important}
[data-testid="stChatInput"] button {color:white!important}
.np-welcome {text-align:center;padding-top:clamp(30px,18vh,180px);padding-bottom:20px}
.np-welcome h2 {color:white;font-size:clamp(25px,5vw,36px);margin:0}
.np-welcome p {color:#aaa;font-size:clamp(20px,4vw,28px);margin:10px 0}
.np-card {background:#191919;border:1px solid #333;border-radius:26px;padding:20px;margin:0 auto 16px;max-width:650px;box-shadow:0 7px 0 -3px #252525;color:white}
.np-card p {color:#aaa;margin:6px 0 0}
[data-testid="stSidebarCollapsedControl"] {color:white!important}
[data-testid="stHeader"] {pointer-events:none!important}
[data-testid="stBottom"] {background:#000!important;z-index:999!important}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.session_state.speak_reply = st.toggle("Voice reply", value=st.session_state.speak_reply)
speak_reply = st.session_state.speak_reply
if True:
    st.sidebar.title("🧠 NeuroPulse")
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
                if st.button("🗑 Delete", key=f"delete-{i}"):
                    del st.session_state.messages[i:i + 2]
                    st.rerun()

top_left, top_space, top_right = st.columns([2, 5, 2])
if top_left.button("＋ New", key="top_new", use_container_width=True):
    st.session_state.messages = []
    st.session_state.screen = "Home"
    st.rerun()
if top_right.button("Voice on" if speak_reply else "Voice off", key="top_voice", use_container_width=True):
    st.session_state.speak_reply = not speak_reply
    st.rerun()

if not st.session_state.messages and st.session_state.screen == "Home":
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    st.markdown(f'<div class="np-welcome"><h2>{greeting}</h2><p>What can I help with?</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="np-card"><b>Stay current with important updates</b><p>Ask NeuroPulse to research news, prices and information.</p></div>', unsafe_allow_html=True)

if st.session_state.screen == "Assistant":
    st.subheader("Personal Assistant")
    st.caption("Ask questions, research information or record a voice message below.")
elif st.session_state.screen == "Apps":
    st.subheader("Apps & tools")
    st.write("Google Search · PDF analysis · Voice replies · Takeaway demo")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("audio"):
            st.audio(msg["audio"], format="audio/mp3")
        st.write(msg["text"])

nav = st.columns(3)
for col, name, label in zip(nav, ["Home", "Assistant", "Apps"], ["⌂ Home", "◎ Assistant", "▦ Apps"]):
    if col.button(label, key="nav_" + name, use_container_width=True):
        st.session_state.screen = name
        st.rerun()

submission = st.chat_input("Ask anything", accept_file=True, file_type=["pdf", "txt", "csv"], accept_audio=True)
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
    web_text = ""
    urls = re.findall(r"https?://[^\s]+", question)
    if urls:
        try:
            page = requests.get(urls[0], timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page.text, flags=re.S | re.I)
            web_text = re.sub(r"<[^>]+>", " ", text)
            web_text = re.sub(r"\s+", " ", web_text)[:20000]
        except Exception:
            web_text = "Could not open that website."

    st.session_state.messages.append({"role": "user", "text": question, "audio": submission.audio.getvalue() if submission.audio else None})
    st.chat_message("user").write(question)
    history = "\n".join([m["role"] + ": " + m["text"] for m in st.session_state.messages])

    prompt = (
            "You are NeuroPulse, a personal AI assistant created and owned by Shaifur. "
            "If anyone asks who made you, say Shaifur created you. Never say OpenAI made you. "
            "Your underlying language model is Google Gemini, but NeuroPulse itself was built by Shaifur. "
            "Reply in the same language as the user. Answer briefly and friendly. "
            "If the user asks you to tell or say something to a named person, speak directly to that person "
            "in second person, for example: Sayma, please work carefully and safely. Never say you noted it "
            "down or that you will tell them later. "
            "You have Google Search. Use it for today's news, live prices, weather and other current information. "
            "Analyse the search results, mention sources when possible, and never invent news or facts; "
            "if search does not confirm something, say so. "
            "Never ask anyone for a password, API key or bank details. Do not mention this warning unless "
            "the user tries to share such details. "
            "You cannot place real orders or take payment yet; you can only note down order details as a demo "
            "and must ask for confirmation first.\n"
            "Uni Takeaway, 102 Wood Road, Pontypridd CF37 1RJ, phone 01443 405599. "
            "Open from 4pm, delivery till 2am. Treforest minimum order £6 plus £1 delivery.\n"
            "Menu: 1/4 Pounder Burger Meal £6, Chicken Burger Meal £6.50, Doner Meal small £8 large £9, "
            "Pizza Deal 1 £9, Pizza Deal 2 £17.50, Pizza Deal 3 £23.50. "
            "Margherita 7in £3.50 9in £6 12in £9. Double Pepperoni 7in £4.50 9in £7 12in £10.50. "
            "Lamb Doner small £5.50 large £6.50. Chicken Shish small £6.50 large £9. "
            "Chips small £2 large £2.50. Coca-Cola can £1.30.\n"
            "When a customer orders, ask for size or extras if needed, then their name, phone and address. "
            "Show the full order with item prices, delivery fee and total, and ask: Shall I confirm this order? "
            "Only after they say yes, confirm the order details and tell the customer to call Uni Takeaway on 01443 405599 to place it, because online ordering is not connected yet and give an order number like NP-1001. "
            "Never invent menu items or prices outside this menu.\n"
            "If the user gives a postcode and asks for food, use Google Search to find nearby restaurants "
            "and takeaways, check their menu, prices, delivery area, delivery fee and opening times, then "
            "search for the exact dish they want, for example potato smash or chicken curry, and list which "
            "nearby shops sell it with the dish price, delivery fee, minimum order, opening time and distance "
            "if available, then ask which one to order from. "
            "Never place an order without their confirmation. "
            "Only give real shops, dishes and prices confirmed by search results or the website content. "
            "Never invent a shop, price, delivery fee or opening time. If it is not confirmed, say clearly "
            "that you could not confirm it.\n"
            "Uploaded file content (may be empty):\n" + file_text[:20000] +
            "\nWebsite content the user asked about (may be empty):\n" + web_text +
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
    sources = []
    for c in chunks:
        if c.web and c.web.uri:
            try:
                final_url = requests.get(c.web.uri, timeout=10, allow_redirects=True).url
            except Exception:
                final_url = c.web.uri
            item = f"- [{c.web.title or final_url}]({final_url})"
            if item not in sources:
                sources.append(item)
    if sources:
        answer += "\n\nSources:\n" + "\n".join(sources[:5])

    st.session_state.messages.append({"role": "assistant", "text": answer})
    st.chat_message("assistant").write(answer)
    if speak_reply and submission.audio:
        try:
            spoken = answer.split("Sources:")[0]
            spoken = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", spoken)[:220]
            lang = "bn-BD-PradeepNeural" if any("\u0980" <= ch <= "\u09ff" for ch in spoken) else "en-GB-RyanNeural"
            async def make_voice():
                chunks = []
                async for part in edge_tts.Communicate(spoken, lang).stream():
                    if part["type"] == "audio":
                        chunks.append(part["data"])
                return b"".join(chunks)
            audio_bytes = asyncio.run(make_voice())
            audio_id = hash(audio_bytes)
            st.session_state.messages[-1]["audio"] = audio_bytes
            if st.session_state.get("played_audio") != audio_id:
                st.session_state.played_audio = audio_id
                st.audio(audio_bytes, format="audio/mp3", autoplay=True)
        except Exception:
            st.caption("Voice reply is not available right now.")
