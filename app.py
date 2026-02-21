import streamlit as st
# Set page config MUST be the first Streamlit command
st.set_page_config(page_title="TOPS Agentic Job Ecosystem", page_icon="🌊", layout="wide")

import time
import os
import io

from utils import extract_text_from_pdf, send_email, format_terminal_logs
from agents import configure_gemini, parse_resume, generate_mock_jobs, write_cover_letter, generate_interview_questions

# Determine if we're running locally. Use secrets if available.
import collections.abc
try:
    # Safely check if secrets exists without triggering the warning banner by catching the underlying exception 
    # and ensuring we only access it if the file exists.
    if os.path.exists(".streamlit/secrets.toml") and "GEMINI_API_KEY" in st.secrets:
        gemini_api_key = st.secrets["GEMINI_API_KEY"]
    else:
        gemini_api_key = None
except Exception:
    gemini_api_key = None

# Initialize Session State Variables
if "logs" not in st.session_state:
    st.session_state.logs = []
if "jobs_identified" not in st.session_state:
    st.session_state.jobs_identified = 0
if "successful_dispatches" not in st.session_state:
    st.session_state.successful_dispatches = 0
if "api_fallbacks" not in st.session_state:
    st.session_state.api_fallbacks = 0
if "candidate_data" not in st.session_state:
    st.session_state.candidate_data = None
if "generated_jobs" not in st.session_state:
    st.session_state.generated_jobs = []
if "interview_prep" not in st.session_state:
    st.session_state.interview_prep = []

def log_event(message: str, is_fallback=False):
    """Appends an event to the session state logs."""
    timestamp = time.strftime("%H:%M:%S")
    st.session_state.logs.append(f"[{timestamp}] {message}")
    if is_fallback:
        st.session_state.api_fallbacks += 1

def load_css():
    """Loads the external CSS file."""
    try:
        with open("style.css", "r") as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("style.css not found. Default Streamlit styling applied.")

def main():
    load_css()
    
    # ------------------
    # Sidebar Configuration
    # ------------------
    with st.sidebar:
        st.image("https://www.tops-int.com/wp-content/themes/tops-child/images/tops-logo.png", use_column_width=True)
        st.title("System Configuration")
        
        # Security Feature: Secrets Fallback
        global gemini_api_key
        if not gemini_api_key:
            gemini_api_key = st.text_input("Gemini API Key", type="password", help="Required: Your Google Generative AI API Key.")
        
        st.subheader("Email Agent Settings")
        sender_email = st.text_input("Sender Email", value="omakwana608@gmail.com")
        app_password = st.text_input("App Password", type="password", value="unfs gbmu zjxh iapq")
        
        st.subheader("Parsing Overrides")
        manual_role_input = st.text_input("Manual Role Override (Optional)", help="If provided, ignores AI-extracted role.")
        preferred_location = st.text_input("Preferred Location", value="Remote")
        
        st.markdown("---")
        if st.button("Reset Session State"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    # Apply configuration if key is provided
    if gemini_api_key:
        configure_gemini(gemini_api_key)
    
    # ------------------
    # Dashboard Header
    # ------------------
    st.markdown('''
        <div class="header-container">
            <div class="header-title">Agentic AI Job Ecosystem</div>
            <div class="header-subtitle">Intelligent Resume Parsing • Opportunity Discovery • Automated Dispatch</div>
        </div>
    ''', unsafe_allow_html=True)
    
    # ------------------
    # Live Analytics Suite
    # ------------------
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="glass-container">', unsafe_allow_html=True)
        st.metric(label="Jobs Identified", value=st.session_state.jobs_identified)
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="glass-container">', unsafe_allow_html=True)
        st.metric(label="Successful Dispatches", value=st.session_state.successful_dispatches)
        st.markdown('</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="glass-container">', unsafe_allow_html=True)
        st.metric(label="API Fallbacks/Skips", value=st.session_state.api_fallbacks)
        st.markdown('</div>', unsafe_allow_html=True)
        
    st.markdown("---")
    
    # ------------------
    # Main Workflow Area
    # ------------------
    col_main, col_terminal = st.columns([1.5, 1])
    
    with col_main:
        st.subheader("1. Intelligent Upload")
        uploaded_file = st.file_uploader("Upload your resume (PDF)", type="pdf")
        
        if uploaded_file and st.button("Initialize Agentic Workflow"):
            if not gemini_api_key:
                st.error("Please provide a Gemini API Key in the sidebar.")
                return

            placeholder = st.empty()
            with placeholder.container():
                st.info("System initializing...")
            
            # Step 1: Intelligent Parsing
            log_event("Starting PDF Extraction...")
            resume_text = extract_text_from_pdf(uploaded_file)
            
            if resume_text.startswith("Error"):
                log_event(f"PDF Parsing Failed: {resume_text}")
                st.error(resume_text)
                return
                
            log_event(f"Extracted {len(resume_text)} characters. Routing to Gemini AI...")
            
            with st.spinner("Analyzing profile via Gemini-1.5-Flash..."):
                candidate_data = parse_resume(resume_text)
                
            # Apply override if specified
            if manual_role_input:
                candidate_data['role'] = manual_role_input
                log_event(f"Applied manual role override: {manual_role_input}")
                
            st.session_state.candidate_data = candidate_data
            log_event(f"Profile Indexed: Role: {candidate_data.get('role', 'Unknown')} | Experience: {candidate_data.get('experience_level', 'Unknown')}")
            
            # Step 2: Simulated Discovery
            log_event(f"Initiating job discovery for '{candidate_data.get('role', 'Unknown')}' in {preferred_location}...")
            with st.spinner("Discovering opportunities..."):
                jobs = generate_mock_jobs(candidate_data.get('role', 'Software Engineer'), preferred_location)
                
            st.session_state.generated_jobs = jobs
            st.session_state.jobs_identified += len(jobs)
            log_event(f"Discovered {len(jobs)} mock opportunities.")
            
            # Step 3: The Dispatch Loop
            st.subheader("2. Dispatch Activity")
            progress_bar = st.progress(0)
            
            for index, job in enumerate(jobs):
                company = job.get('company', 'Unknown Company')
                position = job.get('position', 'Unknown Position')
                recipient_email = "omakwana608+mock@gmail.com" # Routing to user's email for simulation
                
                log_event(f"[{index+1}/{len(jobs)}] Composing hyper-personalized letter for {company}...")
                
                # We need to simulate the delay and show progress
                cover_letter = write_cover_letter(
                    role=candidate_data.get('role', 'Unknown'),
                    company=company,
                    job_title=position,
                    skills=candidate_data.get('skills', []),
                    location=preferred_location
                )
                
                if "Dear Hiring Manager" in cover_letter and "I am writing to express my interest in the None position" not in cover_letter:
                     log_event(f"Warning: Fallback letter generated for {company}.", is_fallback=True)
                
                log_event(f"[{index+1}/{len(jobs)}] Assembling payload and initiating SMTP transport...")
                
                
                subject = f"Application for {position} - Candidate"
                
                # Provide real file buffer for attachment
                success, msg = send_email(
                    sender_email=sender_email,
                    app_password=app_password,
                    recipient_email=recipient_email,
                    subject=subject,
                    body=cover_letter,
                    attachment=uploaded_file,
                    attachment_name="Resume.pdf"
                )
                
                if success:
                    st.session_state.successful_dispatches += 1
                    log_event(f"[{index+1}/{len(jobs)}] ✓ Dispatch successful to {company}.")
                else:
                    log_event(f"[{index+1}/{len(jobs)}] ❌ Dispatch failed: {msg}")
                    if "Authentication Failed" in msg:
                        st.toast("SMTP Authentication Error. Verify your App Password.", icon="🚨")
                
                # SMTP Rate limiting mimicking human behavior
                if index < len(jobs) - 1:
                    wait_time = 20 # 20 second wait requested
                    log_event(f"Throttle active. Sleeping for {wait_time} seconds before next dispatch...")
                    for i in range(wait_time):
                        time.sleep(1)
                        progress_bar.progress((index + (i / wait_time)) / len(jobs))
                else:
                    progress_bar.progress(1.0)
                    
            log_event("Dispatch cycle completed.")
            placeholder.success("Agentic Workflow Completed.")
            
            # Step 4: Post-Process Value
            log_event("Generating tailored interview preparation questions...")
            with st.spinner("Synthesizing expected interview questions..."):
                questions = generate_interview_questions(candidate_data.get('role', 'Unknown'), jobs)
            st.session_state.interview_prep = questions
            st.rerun()
            
        elif st.session_state.candidate_data:
            st.success("Workflow completed for current candidate profile.")
            with st.expander("View Identified Candidate Profile", expanded=False):
                st.json(st.session_state.candidate_data)
                
            with st.expander("View Generated Opportunities", expanded=False):
                for job in st.session_state.generated_jobs:
                    st.markdown(f"**{job.get('position', 'Role')}** at {job.get('company', 'Company')} ({job.get('location', 'Location')})")
            
            if st.session_state.interview_prep:
                st.subheader("3. Post-Process Value: Interview Prep")
                for i, q in enumerate(st.session_state.interview_prep):
                    st.markdown(f"**Q{i+1}:** {q}")
            
    with col_terminal:
        st.subheader("Execution Logs")
        styled_logs = format_terminal_logs(st.session_state.logs)
        # Using a div with overflow-y logic as defined in style.css
        st.markdown(f'''
            <div class="terminal-log" id="term-log">
                {styled_logs}
            </div>
            <script>
                var logDiv = document.getElementById("term-log");
                logDiv.scrollTop = logDiv.scrollHeight;
            </script>
        ''', unsafe_allow_html=True)
        
        # A small info banner
        st.info("System outputs simulated dispatch telemetry. All simulated emails default route to the sender for testing.")


if __name__ == "__main__":
    main()
