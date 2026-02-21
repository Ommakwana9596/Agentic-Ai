import os
import json
import time
import google.generativeai as genai
from google.generativeai.types import generation_types
from utils import extract_json_block

def configure_gemini(api_key: str):
    """Configures the Gemini API client."""
    genai.configure(api_key=api_key)

def fallback_parsing() -> dict:
    """Fallback Engine if Gemini fails for parsing."""
    return {
        "role": "General Professional",
        "skills": ["Communication", "Problem Solving", "Teamwork"],
        "experience_level": "Mid-Level"
    }

def fallback_cover_letter(role: str, company: str, location: str) -> str:
    """Fallback template engine for cover letter generation if Gemini fails."""
    return f"""Dear Hiring Manager at {company},

I am writing to express my interest in the {role} position located in {location}.
With my background and skill set, I believe I can make an immediate impact on your team.
Please find my resume attached for your review.

Thank you for your time and consideration.

Sincerely,
[Your Name]"""

def parse_resume(resume_text: str) -> dict:
    """
    Step 1: Intelligent Parsing. Extracts structured information from the resume.
    Returns a dict with {role, skills, experience_level}.
    """
    model = genai.GenerativeModel('gemini-1.5-flash')
    prompt = f"""
    Analyze the following resume text and extract the candidate's primary job role, an array of key technical and soft skills, and their overall experience level (e.g., Entry-Level, Mid-Level, Senior, Expert).
    
    Return ONLY a valid JSON object with the following structure:
    {{
        "role": "Primary Job Title",
        "skills": ["Skill1", "Skill2", "Skill3"],
        "experience_level": "Experience Level"
    }}
    
    Resume Text:
    {resume_text}
    """
    
    try:
        response = model.generate_content(prompt)
        # Attempt to parse as JSON
        json_str = extract_json_block(response.text)
        return json.loads(json_str)
    except generation_types.StopCandidateException as e:
        print(f"Gemini stopped generation: {e}")
        return fallback_parsing()
    except Exception as e:
        print(f"Gemini API Error (Parsing): {e}")
        return fallback_parsing()

def generate_mock_jobs(role: str, location: str) -> list:
    """
    Step 2: Simulated Discovery. Generates 3 mock opportunities.
    """
    model = genai.GenerativeModel('gemini-1.5-flash')
    prompt = f"""
    Generate 3 realistic mock job opportunities for a {role} based in or remote from {location}.
    Return ONLY a valid JSON array of objects with the following structure:
    [
        {{
            "company": "Company Name",
            "position": "Job Title",
            "location": "Location (Remote/Hybrid/On-site)",
            "email": "hr@company.com"
        }}
    ]
    """
    
    # Pre-defined fallback jobs
    fallback_jobs = [
        {"company": "TechNova Solutions", "position": f"Lead {role}", "location": location, "email": "careers@technovasolutions.mock"},
        {"company": "Global Dynamics", "position": f"Senior {role}", "location": "Remote", "email": "talent@globaldynamics.mock"},
        {"company": "Innovate LLC", "position": f"{role}", "location": location, "email": "hiring@innovatellc.mock"}
    ]
    
    try:
        response = model.generate_content(prompt)
        json_str = extract_json_block(response.text)
        jobs = json.loads(json_str)
        if isinstance(jobs, list) and len(jobs) > 0:
            return jobs[:3]
        return fallback_jobs
    except Exception as e:
        print(f"Gemini API Error (Mock Jobs): {e}")
        return fallback_jobs

def write_cover_letter(role: str, company: str, job_title: str, skills: list, location: str) -> str:
    """
    Step 3.1: Generate a unique, hyper-personalized cover letter.
    """
    model = genai.GenerativeModel('gemini-1.5-pro')
    skills_str = ", ".join(skills)
    
    prompt = f"""
    Write a hyper-personalized, professional, and engaging cover letter for the position of {job_title} at {company}.
    The candidate's primary role is {role} and their key skills are: {skills_str}.
    The candidate prefers {location} settings.
    Ensure the tone is enthusiastic and tailored for a modern tech company. 
    Do not include placeholder brackets like [Your Name] in the signature if it can be avoided, or explicitly state "Please replace with your name". Actually, use "Candidate" as a generic sign-off for this simulation.
    Keep it to 3-4 concise paragraphs.
    """
    
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        # Graceful Degradation on 429 Quota Exceeded or other errors
        print(f"Gemini API Error (Cover Letter): {e}")
        return fallback_cover_letter(job_title, company, location)

def generate_interview_questions(role: str, jobs: list) -> list:
    """
    Step 4: Post-Process Value. Generate 10 tailored interview prep questions.
    """
    model = genai.GenerativeModel('gemini-1.5-flash')
    job_titles = [job.get("position", role) for job in jobs]
    titles_str = ", ".join(job_titles)
    
    prompt = f"""
    Based on the candidate's primary role of {role} and the specific jobs they applied for ({titles_str}), 
    generate a list of exactly 10 highly tailored interview preparation questions.
    Include a mix of technical, behavioral, and situational questions.
    Return ONLY a valid JSON array of strings.
    Example: ["Question 1?", "Question 2?"]
    """
    
    fallback_qs = [
        f"Can you describe your experience as a {role}?",
        "What is your approach to problem-solving?",
        "Describe a time you had to overcome a challenge at work.",
        "Where do you see yourself in 5 years?",
        "Why are you interested in these specific companies?"
    ]
    
    try:
        response = model.generate_content(prompt)
        json_str = extract_json_block(response.text)
        questions = json.loads(json_str)
        if isinstance(questions, list) and len(questions) > 0:
            return questions[:10]
        return fallback_qs
    except Exception as e:
        print(f"Gemini API Error (Interview Qs): {e}")
        return fallback_qs
