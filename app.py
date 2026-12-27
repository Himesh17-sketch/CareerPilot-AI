import os
import json
import re
from typing import Dict, List, Any

import requests
import streamlit as st
import pandas as pd
from pypdf import PdfReader

st.set_page_config(page_title="CareerPilot AI", page_icon="🧭", layout="wide")

# ----------------------------- Configuration -----------------------------
GROQ_API_KEY = st.secrets.get("GROQ_API_KEY", os.getenv("GROQ_API_KEY", ""))
GROQ_MODEL = st.secrets.get(
    "GROQ_MODEL", os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
)
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

CAREER_PROFILES = {
    "Data Analyst": {
        "skills": ["Python", "SQL", "Excel", "Statistics", "Power BI", "Data Visualization"],
        "projects": ["Sales dashboard", "Customer churn analysis", "Exploratory data analysis"],
        "summary": "Turns raw data into useful business insights and reports."
    },
    "Python Developer": {
        "skills": ["Python", "OOP", "Git", "APIs", "SQL", "Testing"],
        "projects": ["REST API", "Task manager", "Automation tool"],
        "summary": "Builds applications, scripts, APIs and backend services with Python."
    },
    "Machine Learning Engineer": {
        "skills": ["Python", "Statistics", "Pandas", "NumPy", "Scikit-learn", "Machine Learning"],
        "projects": ["House price prediction", "Customer segmentation", "Recommendation system"],
        "summary": "Builds and evaluates models that learn patterns from data."
    },
    "Frontend Developer": {
        "skills": ["HTML", "CSS", "JavaScript", "React", "Git", "Responsive Design"],
        "projects": ["Portfolio website", "E-commerce interface", "Admin dashboard"],
        "summary": "Builds the interfaces people use in websites and web applications."
    },
    "Backend Developer": {
        "skills": ["Python", "APIs", "SQL", "Databases", "Git", "Authentication"],
        "projects": ["REST API", "Authentication service", "Inventory backend"],
        "summary": "Builds server-side logic, APIs and data systems."
    },
    "Cybersecurity Analyst": {
        "skills": ["Networking", "Linux", "Python", "Security Fundamentals", "Log Analysis", "SIEM"],
        "projects": ["Log analyzer", "Network monitoring lab", "Security checklist tool"],
        "summary": "Monitors systems, investigates risks and helps protect digital assets."
    },
}

def extract_pdf_text(uploaded_file) -> str:
    try:
        reader = PdfReader(uploaded_file)
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n".join(pages).strip()
    except Exception as exc:
        raise ValueError(f"Could not read this PDF: {exc}")

def normalize_skills(text: str) -> List[str]:
    known = sorted(
        {skill for profile in CAREER_PROFILES.values() for skill in profile["skills"]},
        key=len,
        reverse=True,
    )
    lower = text.lower()
    found = []
    for skill in known:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    # Include common synonyms/variants.
    aliases = {
        "Power BI": ["powerbi", "power-bi"],
        "Machine Learning": ["ml", "machine learning"],
        "Responsive Design": ["responsive web design"],
        "APIs": ["api", "rest api", "restful api"],
        "Databases": ["database", "dbms"],
        "Statistics": ["statistical analysis"],
    }
    for canonical, variants in aliases.items():
        if any(v in lower for v in variants) and canonical not in found:
            found.append(canonical)
    return sorted(set(found))

def deterministic_match(skills: List[str]) -> pd.DataFrame:
    rows = []
    skill_set = {s.lower() for s in skills}
    for role, profile in CAREER_PROFILES.items():
        required = profile["skills"]
        matched = [s for s in required if s.lower() in skill_set]
        missing = [s for s in required if s.lower() not in skill_set]
        score = round(100 * len(matched) / len(required))
        rows.append({
            "Career path": role,
            "Match score": score,
            "Matched skills": ", ".join(matched) if matched else "None detected",
            "Skills to build": ", ".join(missing),
            "Why this role": profile["summary"],
        })
    return pd.DataFrame(rows).sort_values("Match score", ascending=False).reset_index(drop=True)

def groq_chat(messages: List[Dict[str, str]], temperature: float = 0.3) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("No Groq API key configured. Add GROQ_API_KEY to .env or Streamlit secrets.")
    response = requests.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": temperature,
        },
        timeout=60,
    )
    if response.status_code >= 400:
        try:
            detail = response.json().get("error", {}).get("message", response.text)
        except Exception:
            detail = response.text
        raise RuntimeError(f"AI API error ({response.status_code}): {detail}")
    data = response.json()
    return data["choices"][0]["message"]["content"].strip()

def career_agent(profile_text: str, skills: List[str], goal: str, timeframe: str) -> str:
    system = """You are CareerPilot AI, a practical and honest career guidance agent.
Use only evidence from the user's profile and clearly label assumptions.
Do not invent qualifications, job offers, salary guarantees, or employment outcomes.
Give realistic, actionable advice. Treat career matching as guidance, not a definitive assessment.
Return clear Markdown with headings and concise bullet points."""
    user = f"""
User's target (if any): {goal or 'Not specified'}
Available time for learning: {timeframe}
Detected skills: {', '.join(skills) if skills else 'No skills confidently detected'}
Resume/profile text:
{profile_text[:10000]}

Please provide:
1. A short profile summary.
2. Three suitable career paths, explaining the evidence and uncertainty.
3. The most important skill gaps for the strongest-fit path.
4. Three portfolio projects, ordered from easier to harder.
5. A practical learning roadmap for the stated timeframe.
6. Five next actions the user can take this week.
Do not claim to have searched live job listings.
"""
    return groq_chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])

def mentor_reply(question: str, profile_text: str, skills: List[str], target_role: str) -> str:
    system = """You are CareerPilot AI, a supportive but realistic career mentor.
Personalize answers using the supplied profile. If information is missing, say what is missing.
Never guarantee jobs, salaries, admissions, or outcomes. Do not fabricate live vacancies."""
    context = f"""
Target role: {target_role or 'Not selected'}
Detected skills: {', '.join(skills) if skills else 'Not detected'}
Profile/resume excerpt: {profile_text[:5000]}
"""
    return groq_chat([
        {"role": "system", "content": system},
        {"role": "user", "content": context + "\nUser question: " + question},
    ], temperature=0.5)

# ----------------------------- Session state -----------------------------
for key, default in {
    "profile_text": "",
    "skills": [],
    "analysis": "",
    "match_df": None,
    "chat_history": [],
    "target_role": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ----------------------------- UI -----------------------------
st.markdown("""
<style>
    .main {background: #f7f9fc;}
    .hero {
        padding: 1.4rem 1.6rem; border-radius: 18px;
        background: linear-gradient(115deg, #10233f, #174f82);
        color: white; margin-bottom: 1rem;
    }
    .hero h1 {color: white; margin: 0;}
    .hero p {color: #d9e8f7; margin: .35rem 0 0 0;}
    div[data-testid="stMetric"] {
        background: white; padding: 14px; border-radius: 12px;
        border: 1px solid #e7edf5;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🧭 CareerPilot AI</h1>
  <p>Your personal AI career guidance agent — understand your skills, explore career paths, and build a plan.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Your profile")
    st.caption("Start with a resume PDF or enter your profile manually.")
    uploaded = st.file_uploader("Upload resume (PDF)", type=["pdf"])
    if uploaded is not None:
        if st.button("Extract resume text", use_container_width=True):
            try:
                st.session_state.profile_text = extract_pdf_text(uploaded)
                st.session_state.skills = normalize_skills(st.session_state.profile_text)
                st.success("Resume text extracted.")
            except ValueError as e:
                st.error(str(e))
    manual = st.text_area(
        "Or paste your profile / resume text",
        value=st.session_state.profile_text,
        height=190,
        placeholder="Example: BCA student, Python, SQL, Excel, built a house price prediction project..."
    )
    if st.button("Save profile", type="primary", use_container_width=True):
        st.session_state.profile_text = manual.strip()
        st.session_state.skills = normalize_skills(manual)
        st.success("Profile saved.")
    st.caption("Detected skills")
    if st.session_state.skills:
        st.write(", ".join(st.session_state.skills))
    else:
        st.info("No skills detected yet. Add your profile text.")
    st.divider()
    st.caption("AI status")
    if GROQ_API_KEY:
        st.success(f"API key configured · {GROQ_MODEL}")
    else:
        st.warning("Demo mode: add a Groq API key to enable AI-generated advice.")

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Career Dashboard", "🧠 AI Career Agent", "🎯 Skill Gap", "💬 Career Mentor"
])

with tab1:
    st.subheader("Career overview")
    skills = st.session_state.skills
    df = deterministic_match(skills)
    c1, c2, c3 = st.columns(3)
    c1.metric("Skills detected", len(skills))
    c2.metric("Career paths", len(CAREER_PROFILES))
    c3.metric("Top match", df.iloc[0]["Career path"] if len(skills) else "Add profile")
    if skills:
        st.markdown("#### Your strongest career matches")
        st.dataframe(
            df[["Career path", "Match score", "Matched skills"]],
            use_container_width=True,
            hide_index=True,
        )
        st.caption("Match score = detected required skills ÷ skills in this demo role profile. It is an indicative comparison, not a hiring probability.")
    else:
        st.info("Upload a PDF resume or paste your skills and education in the sidebar to generate your dashboard.")
    st.markdown("#### How CareerPilot works")
    st.write("1. Extracts or accepts your profile information.")
    st.write("2. Uses a transparent skills-to-role matching tool.")
    st.write("3. Uses an LLM to explain career options and build a personalized action plan.")

with tab2:
    st.subheader("AI career analysis")
    goal = st.text_input("What career are you interested in? (optional)", placeholder="e.g. Data Analyst")
    timeframe = st.selectbox("How much time can you spend learning?", ["30 days", "60 days", "90 days", "6 months"])
    if st.button("Run AI Career Agent", type="primary"):
        if not st.session_state.profile_text and not st.session_state.skills:
            st.warning("Add your resume or profile in the sidebar first.")
        elif not GROQ_API_KEY:
            st.warning("AI mode needs a Groq API key. Your skills dashboard and matching tools work without it.")
        else:
            with st.spinner("CareerPilot is analyzing your profile and planning your next steps..."):
                try:
                    st.session_state.analysis = career_agent(
                        st.session_state.profile_text,
                        st.session_state.skills,
                        goal,
                        timeframe,
                    )
                    st.session_state.target_role = goal
                except Exception as e:
                    st.error(str(e))
    if st.session_state.analysis:
        st.markdown(st.session_state.analysis)

with tab3:
    st.subheader("Skill gap analyzer")
    df = deterministic_match(st.session_state.skills)
    roles = list(CAREER_PROFILES.keys())
    default_index = roles.index(st.session_state.target_role) if st.session_state.target_role in roles else 0
    selected = st.selectbox("Choose a target career", roles, index=default_index)
    required = CAREER_PROFILES[selected]["skills"]
    current = {s.lower() for s in st.session_state.skills}
    matched = [s for s in required if s.lower() in current]
    missing = [s for s in required if s.lower() not in current]
    a, b = st.columns(2)
    a.metric("Skills matched", f"{len(matched)} / {len(required)}")
    b.metric("Skills to develop", len(missing))
    st.progress(len(matched) / len(required))
    left, right = st.columns(2)
    with left:
        st.markdown("**Skills you already have**")
        if matched:
            for s in matched: st.success(s)
        else:
            st.info("No matching skills detected yet.")
    with right:
        st.markdown("**Skills to develop**")
        for s in missing: st.warning(s)
    st.markdown("**Suggested portfolio projects**")
    for i, project in enumerate(CAREER_PROFILES[selected]["projects"], 1):
        st.write(f"{i}. {project}")
    st.caption("The built-in role profiles are starter examples. Expand them with verified requirements for your target roles.")

with tab4:
    st.subheader("Ask your AI career mentor")
    if not GROQ_API_KEY:
        st.info("Configure your Groq API key to chat with the AI mentor.")
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("Ask about career paths, skills, projects or interviews...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            if not GROQ_API_KEY:
                answer = "Please configure your Groq API key to enable the AI mentor."
                st.info(answer)
            else:
                try:
                    with st.spinner("Thinking..."):
                        answer = mentor_reply(
                            prompt,
                            st.session_state.profile_text,
                            st.session_state.skills,
                            st.session_state.target_role,
                        )
                    st.markdown(answer)
                except Exception as e:
                    answer = f"Sorry, the AI request failed: {e}"
                    st.error(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})

st.divider()
st.caption("CareerPilot AI · Hackathon MVP · Career guidance is informational and should be combined with your own research.")
