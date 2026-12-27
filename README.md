# CareerPilot AI — AI Career Agent

CareerPilot AI is a hackathon MVP that helps students and early-career users understand their skills, compare career paths, identify skill gaps, and create a learning plan.

## Features

- Resume PDF text extraction
- Manual profile input
- Skill detection from a starter skill dictionary
- Transparent matching against six example career profiles
- Skill gap analysis and portfolio project suggestions
- LLM-powered career analysis and AI mentor chat (Groq API)
- Demo mode: profile parsing and skills matching work without an API key

## Run locally

1. Install Python 3.10 or newer.
2. Extract this ZIP and open the folder in VS Code.
3. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Optional: configure the AI API key.

   Copy `.env.example` to `.env`, then set `GROQ_API_KEY`.
   The app reads environment variables. For local PowerShell, you can also run:

   ```powershell
   $env:GROQ_API_KEY="your_api_key_here"
   ```

   Never upload your `.env` file or expose your API key in GitHub.

6. Start the app:

   ```powershell
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud

1. Create a public GitHub repository and upload `app.py`, `requirements.txt`, and `README.md`.
2. In Streamlit Community Cloud, create an app from that repository and select `app.py`.
3. In the app's Settings → Secrets, add:

   ```toml
   GROQ_API_KEY = "your_api_key_here"
   GROQ_MODEL = "llama-3.3-70b-versatile"
   ```

4. Redeploy and test the public URL.

Check the provider's current model availability and API limits before deployment. The model name is configurable.

## Important limitations / honest demo notes

- The built-in career profiles are starter examples, not a live labor-market database.
- The match score is a simple skills overlap calculation, not a probability of getting hired.
- PDF extraction may not work on scanned/image-only resumes.
- The AI does not search live vacancies or guarantee employment.
- Do not upload sensitive personal information unless you are comfortable sharing it with the configured AI provider.

## Hackathon demo flow (under 3 minutes)

1. Open the deployed app and explain the problem (15–20 seconds).
2. Paste a sample student profile or upload a test resume (25 seconds).
3. Show detected skills and the career dashboard (25 seconds).
4. Select a target role and show the skill gap (25 seconds).
5. Run the AI Career Agent and show its roadmap (40 seconds).
6. Ask the AI mentor one question (20 seconds).
7. Close with the impact and future scope (10 seconds).

## Suggested next improvements

- Add user authentication and persistent profiles.
- Expand role profiles using trusted, cited job descriptions.
- Add export-to-PDF for the roadmap.
- Add a resume improvement checklist.
- Add a tool-calling agent loop and resource retrieval with source links.
