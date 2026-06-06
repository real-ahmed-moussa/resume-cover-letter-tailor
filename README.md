# 📌 Resume & Cover Letter Tailor

> A six-agent CrewAI pipeline that turns a generic resume into a tailored, ATS-optimised application package — resume, cover letter, and QA report — in minutes.

## 📖 Overview
 - Implements a sequential six-agent pipeline using CrewAI and GPT-4o-mini to automate resume and cover letter tailoring for any job posting
 - Separates strategy from execution: a dedicated Resume Strategist agent diagnoses gaps and briefs the writers, while writer agents implement without fabricating credentials
 - Built as a Gradio web app deployable on Hugging Face Spaces, with live per-agent progress streaming and three downloadable `.docx` outputs per run
 - All agent roles, goals, backstories, and task schemas are defined in YAML configuration files, keeping every prompt decoupled from Python source code

## 🏢 Business Impact
Customising application materials for every job posting is time-intensive and inconsistent when done manually. This pipeline reduces that work to minutes by automating company research, ATS keyword extraction, resume rewriting, and quality review through six specialised agents running in sequence. Every rewrite is hard-constrained to information already in the original resume, so no inflated claims reach the hiring manager. The QA agent's structured verdict system — Ready to Submit, Minor Revisions, or Major Revisions — provides a quality gate before submission, making the output suitable for direct use rather than a first draft to be corrected by hand.

## 🚀 Features
✅ **Six-Agent Sequential Pipeline:** Company research, JD analysis, strategy briefing, resume rewriting, cover letter writing, and QA review run in a defined order, each passing its output as context to the next agent.  
✅ **Zero-Fabrication Constraint:** All writer agents are hard-constrained to reframe only what appears in the original resume — no invented metrics, titles, employers, dates, or certifications.  
✅ **ATS Keyword Optimisation:** The JD Analyst extracts exact phrases from the job description verbatim, and the Resume Writer integrates them naturally throughout the tailored output.  
✅ **Live Progress Streaming:** Per-agent status updates render in real time in the Gradio UI, showing completed, running, and waiting states across all six agents simultaneously.  
✅ **Three Downloadable Outputs:** Tailored resume, personalised cover letter, and a structured QA report are each exported as `.docx` files available for download the moment the pipeline finishes.  
✅ **Configurable Tone and ATS Mode:** Users choose from Professional, Conversational, Technical, or Executive tone and can toggle ATS keyword maximisation as an independent option.  

## ⚙️ Tech Stack
| Technology                  | Purpose                                                                                    |
| --------------------------- | ------------------------------------------------------------------------------------------ |
| `Python 3.10+`              | Core language for pipeline orchestration, UI, and all utility modules                     |
| `CrewAI`                    | Multi-agent orchestration framework that wires the six agents and manages sequential tasks |
| `GPT-4o-mini`               | LLM backbone powering all six agents at temperature 0.2                                   |
| `Gradio`                    | Web UI with real-time streaming of per-agent progress and file download widgets            |
| `pdfplumber`                | Primary PDF parser; handles table-based and complex resume layouts                         |
| `pypdf`                     | Fallback PDF parser used when pdfplumber is unavailable                                    |
| `python-docx`               | Converts markdown output from writer agents into downloadable `.docx` files                |
| `ddgs`                      | DuckDuckGo search client used by the Company Researcher to retrieve public company data    |
| `beautifulsoup4`            | HTML sanitisation and text extraction from scraped company web pages                       |
| `requests`                  | HTTP client for fetching company website content during the research stage                 |

## 📂 Project Structure
<pre>
📦 Resume & Cover Letter Tailor
 ┣ 📂 crew
 ┃ ┣ 📂 config
 ┃ ┃ ┣ 📜 agents.yaml
 ┃ ┃ ┗ 📜 tasks.yaml
 ┃ ┣ 📜 __init__.py
 ┃ ┣ 📜 crew.py
 ┃ ┗ 📜 tools.py
 ┣ 📂 utils
 ┃ ┣ 📜 __init__.py
 ┃ ┣ 📜 exporter.py
 ┃ ┗ 📜 parser.py
 ┣ 📜 app.py
 ┣ 📜 requirements.txt
 ┗ 📜 README.md
</pre>

> **Why YAML configs?** All agent roles, goals, backstories, task descriptions, and expected outputs live in `crew/config/agents.yaml` and `crew/config/tasks.yaml` — keeping prompt logic fully decoupled from Python so agent behaviour can be iterated without touching source code.

## 🛠️ Installation

1️⃣ **Clone the repository and install dependencies**
<pre>
git clone https://github.com/real-ahmed-moussa/resume-cover-letter-tailor.git
cd resume-cover-letter-tailor
pip install -r requirements.txt
</pre>

2️⃣ **Configure environment variables**
<pre>
cp .env.example .env
# Open .env and set OPENAI_API_KEY to your key
</pre>

| Variable          | Required | Default       | Description                                      |
| ----------------- | -------- | ------------- | ------------------------------------------------ |
| `OPENAI_API_KEY`  | Yes      | —             | OpenAI API key                                   |
| `MODEL`           | No       | `gpt-4o-mini` | Any OpenAI-compatible model identifier           |

3️⃣ **Launch the app**
<pre>
python app.py
</pre>

Open `http://localhost:7860` in your browser. Upload a resume (PDF or DOCX) or paste the text directly, enter the job description and company name, then click **Run pipeline**.

4️⃣ **Deploy to Hugging Face Spaces (optional)**
<pre>
# Create a new Space (SDK: Gradio) at huggingface.co/new-space
# Push this repository to the Space's Git remote
# Add OPENAI_API_KEY as a Space secret under Settings → Variables and secrets
</pre>

The Space picks up `app_file: app.py` from the YAML header in this README and installs `requirements.txt` automatically.

## 📊 Results
 - **Task:** End-to-end agentic pipeline for tailoring job application materials — resume, cover letter, and QA report — to any job description
 - **Pipeline output:** Six agents complete sequentially per run, producing three distinct `.docx` deliverables ready for download
 - **Zero fabrication:** All writer agents are constrained to the original resume content; no credentials, metrics, titles, or employers are invented across any run
 - **QA coverage:** The QA Reviewer audits across seven dimensions — factual alignment, ATS keyword coverage, tone coherence, formatting, and company-specificity — and issues a structured verdict of Ready to Submit, Minor Revisions, or Major Revisions
 - **Document compatibility:** Handles PDF resumes including table-based layouts via `pdfplumber`, with `pypdf` as a transparent fallback

## 📝 License
This project is shared for portfolio purposes only and may not be used for commercial purposes without permission.
