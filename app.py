import streamlit as st
from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME
from drive_uploader import upload_pdf

from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

# ---------------- UI THEME ----------------

st.set_page_config(
    page_title="AI Resume Agent",
    page_icon="📄",
    layout="wide"
)

st.markdown("""
<style>
.block-container {padding-top: 1.5rem;}
.main-title {
    font-size: 32px;
    font-weight: 700;
    color: #0b2e8a;
}
.sub-title {
    color: #555;
    margin-bottom: 20px;
}
.card {
    background: #ffffff;
    padding: 18px;
    border-radius: 14px;
    box-shadow: 0px 4px 18px rgba(0,0,0,0.06);
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">AI Resume Generator Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Production Ready • ATS Safe • PDF + Drive Upload</div>', unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.header("⚙ Settings")
    temperature = st.slider("Response Creativity", 0.0, 1.0, 0.3)
    st.caption("Lower = more factual resume")

# ---------------- INIT ----------------

client = Groq(api_key=GROQ_API_KEY)

# ---------------- SESSION ----------------

if "msgs" not in st.session_state:
    st.session_state.msgs = [
        {
            "role": "system",
            "content": """
You are a resume agent.
Ask one question at a time and collect resume data.
Do NOT generate resume yet.
When complete say RESUME_READY
"""
        }
    ]

# ---------------- CHAT CARD ----------------

st.markdown('<div class="card">', unsafe_allow_html=True)

for m in st.session_state.msgs[1:]:
    with st.chat_message(m["role"]):
        st.write(m["content"])

user_input = st.chat_input("Enter resume details...")

if user_input:
    st.session_state.msgs.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.write(user_input)

    with st.spinner("Agent thinking..."):
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=st.session_state.msgs[-14:],
            temperature=temperature
        )

    reply = resp.choices[0].message.content.replace("RESUME_READY", "").strip()

    st.session_state.msgs.append({"role": "assistant", "content": reply})

    with st.chat_message("assistant"):
        st.write(reply)

st.markdown('</div>', unsafe_allow_html=True)

# ---------------- GENERATE BUTTON ----------------

st.divider()

col1, col2 = st.columns([1,2])

with col1:
    generate = st.button("📄 Generate Resume", use_container_width=True)

# ---------------- RESUME GENERATION ----------------

if generate:

    convo = "\n".join(
        m["content"]
        for m in st.session_state.msgs
        if m["role"] != "system"
    )

    prompt = """
Generate a clean ATS resume ONLY.
No markdown. No explanation.

Sections:
Name
Contact
Summary
Skills
Education
Projects
Experience
Certifications
Achievements
"""

    with st.spinner("Building Resume..."):
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role":"user","content":prompt+"\n"+convo}],
            temperature=0.2
        )

    resume_text = resp.choices[0].message.content

    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Resume Preview")
        st.text_area("", resume_text, height=420)
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- PDF BUILD ----------------

    DARK_BLUE = HexColor("#0b2e8a")

    name_style = ParagraphStyle("Name", fontSize=22, alignment=TA_CENTER,
                                spaceAfter=12, leading=24, textColor=DARK_BLUE)

    heading_style = ParagraphStyle("Heading", fontSize=13,
                                   textColor=DARK_BLUE, spaceAfter=2, leading=15)

    body_style = ParagraphStyle("Body", fontSize=12, leading=14)

    doc = SimpleDocTemplate(
        "resume.pdf",
        pagesize=A4,
        leftMargin=55,
        rightMargin=55,
        topMargin=45,
        bottomMargin=45
    )

    story = []
    lines = [l.strip() for l in resume_text.split("\n") if l.strip()]

    story.append(Paragraph(f"<b>{lines[0]}</b>", name_style))
    story.append(Spacer(1,4))

    heading_words = ["summary","skills","education","projects",
                     "experience","certifications","achievements"]

    for line in lines[1:]:
        if line.lower().replace(":","") in heading_words:
            story.append(Paragraph(f"<b>{line.upper()}</b>", heading_style))
            story.append(Spacer(1,2))
        else:
            story.append(Paragraph(line, body_style))
            story.append(Spacer(1,4))

    doc.build(story)

    # ---------------- ACTIONS ----------------

    c1, c2 = st.columns(2)

    with c1:
        with open("resume.pdf","rb") as f:
            st.download_button("⬇ Download PDF", f, "resume.pdf",
                               use_container_width=True)

    with c2:
        with st.spinner("Uploading to Drive..."):
            link = upload_pdf("resume.pdf","chat_resume.pdf")
        st.success("Drive Upload Ready")
        st.code(link)
