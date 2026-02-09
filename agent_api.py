from fastapi import FastAPI
from pydantic import BaseModel
from langchain_groq import ChatGroq

# -------- CONFIG --------

GROQ_API_KEY = 
MODEL_NAME = "llama-3.1-8b-instant"

llm = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name=MODEL_NAME,
    temperature=0
)

app = FastAPI()

# -------- SESSION STORAGE --------

class SessionData:
    def __init__(self):
        self.step = 0
        self.collected_data = {}
        self.conversation = []
        self.started = False

sessions = {}

# -------- FIELDS TO COLLECT --------

FIELDS = {
    "name": "Let's build your resume! What is your full name?",
    "email": "What is your email address?",
    "phone": "What is your phone number?",
    "location": "What is your current location? (City, State/Country)",
    "linkedin": "Do you have a LinkedIn profile? (Paste URL or type 'None')",
    "github": "Do you have a GitHub/Portfolio link? (Paste URL or type 'None')",
    "role": "What job role or position are you targeting? (e.g., Software Engineer, Data Analyst)",
    "summary": "Write a brief professional summary about yourself (2-3 sentences highlighting your experience and strengths).",
    "years_experience": "How many years of professional experience do you have?",
    
    "technical_skills": "List your technical skills (e.g., Programming languages, frameworks, tools). Separate with commas.",
    "soft_skills": "What are your key soft skills? (e.g., Leadership, Communication, Problem-solving, Teamwork)",
    "languages": "What languages do you speak? (e.g., English - Fluent, Hindi - Native)",
    
    "education_degree": "What is your highest degree? (e.g., Bachelor of Technology in Computer Science)",
    "education_university": "Which university/college did you attend?",
    "education_year": "What year did you graduate (or expected graduation)?",
    "education_gpa": "What was your GPA/percentage? (Type 'N/A' if you prefer not to mention)",
    "relevant_coursework": "Any relevant coursework or specializations? (or type 'None')",
    
    "experience_1_title": "Let's add your work experience. What was your most recent job title?",
    "experience_1_company": "Which company did you work for?",
    "experience_1_duration": "What was the duration? (e.g., Jan 2022 - Present or Jan 2022 - Dec 2023)",
    "experience_1_responsibilities": "Describe your key responsibilities and achievements in this role (use bullet points or separate with semicolons).",
    
    "experience_2": "Do you have another work experience to add? (Type the job title and company, or 'None' to skip)",
    "experience_2_details": "Describe the duration, responsibilities, and achievements for this role.",
    
    "project_1_name": "Let's add your projects. What is the name of your first major project?",
    "project_1_description": "Briefly describe this project - what it does, technologies used, and your role.",
    "project_1_impact": "What was the impact or outcome of this project? (e.g., improved efficiency by 30%, used by 1000+ users)",
    
    "project_2_name": "What is your second project? (or type 'None' to skip)",
    "project_2_description": "Describe this project briefly.",
    
    "project_3_name": "Any third project to add? (or type 'None' to skip)",
    "project_3_description": "Describe this project.",
    
    "certifications": "List any certifications you have (e.g., AWS Certified, Google Analytics). Separate with commas or type 'None'.",
    "awards": "Any awards or recognitions you've received? (or type 'None')",
    "achievements": "What are your top 2-3 professional achievements or accomplishments?",
    "volunteer": "Any volunteer work or leadership roles? (or type 'None')",
    "interests": "Any relevant hobbies or interests you'd like to mention? (or type 'None')"
}

# -------- MODEL --------

class ChatReq(BaseModel):
    message: str
    session_id: str = "default"

# -------- ENDPOINT --------

@app.post("/chat")
def chat(req: ChatReq):
    session_id = req.session_id
    
    # Initialize session if new
    if session_id not in sessions:
        sessions[session_id] = SessionData()
    
    session = sessions[session_id]
    user_msg = req.message.strip()
    
    # Handle initial start
    if not session.started and user_msg.lower() == "start":
        session.started = True
        first_question = list(FIELDS.values())[0]
        session.conversation.append(f"Assistant: {first_question}")
        return {"reply": first_question}
    
    # Store user message in conversation
    session.conversation.append(f"User: {user_msg}")
    
    # Check if user wants to generate resume
    if "generate" in user_msg.lower() and "resume" in user_msg.lower():
        # Build resume from collected data
        resume_prompt = f"""
You are a professional resume writer. Create a clean, ATS-friendly resume using ONLY the information provided below.

STRICT RULES:
- DO NOT add any explanations, tips, templates, or extra text
- DO NOT add placeholder text or examples
- ONLY use information that was actually provided by the user
- If user said "None" or "N/A" for something, skip that section
- Format it professionally with clear sections
- Use bullet points for experience and projects
- Keep it to 1-2 pages worth of content

Conversation History:
{chr(10).join(session.conversation)}

Create a professional resume with these sections (in order):

1. [FULL NAME] - centered, large font
2. CONTACT INFORMATION - Email | Phone | Location | LinkedIn | GitHub (only if provided)
3. PROFESSIONAL SUMMARY - 2-3 impactful sentences
4. SKILLS
   - Technical Skills: (list)
   - Soft Skills: (list)
   - Languages: (if provided)
5. WORK EXPERIENCE
   - Job Title | Company | Duration
   - • Bullet points for responsibilities and achievements
   - (repeat for each experience)
6. EDUCATION
   - Degree, University, Graduation Year
   - GPA/Percentage (if provided)
   - Relevant Coursework (if provided)
7. PROJECTS
   - Project Name
   - • Description and technologies
   - • Impact/outcome
   - (repeat for each project)
8. CERTIFICATIONS & AWARDS (if any provided)
9. ACHIEVEMENTS (if provided)
10. VOLUNTEER WORK (if provided)
11. INTERESTS (if provided)

Use professional formatting. Start DIRECTLY with the name - no preamble.
"""
        
        response = llm.predict(resume_prompt)
        return {"reply": response}
    
    # Ask next question
    field_names = list(FIELDS.keys())
    
    if session.step > 0:
        # Store previous answer
        prev_field = field_names[session.step - 1]
        session.collected_data[prev_field] = user_msg
    
    if session.step < len(field_names):
        current_field = field_names[session.step]
        question = FIELDS[current_field]
        session.step += 1
        
        session.conversation.append(f"Assistant: {question}")
        return {"reply": question}
    
    # All fields collected
    return {
        "reply": "Perfect! I have collected all your information. 🎉\n\nClick the '📄 Generate Resume' button below to create your professional ATS-friendly resume!"
    }

@app.get("/")
def root():
    return {"message": "Resume Builder API is running!"}