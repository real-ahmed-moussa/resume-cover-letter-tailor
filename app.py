"""Gradio UI for the CrewAI resume + cover letter pipeline."""

import queue
import sys
import threading
from datetime import datetime
from pathlib import Path

import gradio as gr

sys.path.insert(0, str(Path(__file__).parent))

from crew import ResumeCrew
from utils.exporter import markdown_to_docx
from utils.parser import parse_resume_file


AGENT_LABELS = [
    "Company researcher",
    "JD analyst",
    "Resume strategist",
    "Resume writer",
    "Cover letter writer",
    "QA reviewer",
]

TASK_NAME_TO_INDEX = {
    "research_company": 0,
    "analyse_jd": 1,
    "build_strategy": 2,
    "write_resume": 3,
    "write_cover_letter": 4,
    "qa_review": 5,
}

PLACEHOLDER_RESUME = """\
Jane Smith
jane.smith@email.com | linkedin.com/in/janesmith | github.com/janesmith

SUMMARY
Software engineer with 5 years of experience building scalable web applications.

EXPERIENCE
Senior Software Engineer — Acme Corp (2021–Present)
- Led migration of monolith to microservices, cutting deployment time by 40%
- Owned the payments service handling $2M/day in transaction volume

SKILLS
Python, Go, Kubernetes, PostgreSQL, React
"""

PLACEHOLDER_JD = """\
Senior Backend Engineer — FinTech Startup

We're looking for a Senior Backend Engineer to join our platform team.
You will design and own critical payment infrastructure serving millions of users.

Requirements:
- 4+ years of backend engineering experience
- Proficiency in Python or Go
- Experience with distributed systems and event-driven architecture
"""


def _extract_task_name(task_output) -> str | None:
    for attr in ("name", "task_name"):
        value = getattr(task_output, attr, None)
        if isinstance(value, str) and value in TASK_NAME_TO_INDEX:
            return value

    description = getattr(task_output, "description", "") or ""
    mapping = {
        "Research the following target company": "research_company",
        "Analyse the following job description thoroughly": "analyse_jd",
        "Produce a detailed strategy brief": "build_strategy",
        "produce a fully rewritten, tailored resume": "write_resume",
        "Write a professional one-page cover letter": "write_cover_letter",
        "Perform a comprehensive quality review": "qa_review",
    }
    desc_lower = description.lower()
    for needle, task_name in mapping.items():
        if needle.lower() in desc_lower:
            return task_name
    return None


def run_pipeline(
    resume_file,
    resume_text_input: str,
    job_description: str,
    tone: str,
    ats_optimise: bool,
    company_name: str,
    company_website: str,
    generate_cover_letter: bool,
):
    if not job_description or not job_description.strip():
        yield (_status_html(0), "Please paste a job description before running.", "", "", "", None, None)
        return

    candidate_resume = ""
    if resume_file is not None:
        try:
            parsed = parse_resume_file(resume_file.name)
            if parsed.strip():
                candidate_resume = parsed
        except Exception as exc:
            yield (_status_html(0), f"Resume parsing failed: {exc}", "", "", "", None, None)
            return

    if not candidate_resume and resume_text_input and resume_text_input.strip():
        candidate_resume = resume_text_input.strip()

    if not candidate_resume:
        yield (_status_html(0), "Could not extract text from the resume.", "", "", "", None, None)
        return

    jd_with_tone = job_description.strip()
    if tone != "Professional":
        jd_with_tone += f"\n\n[Tone instruction: write in a {tone.lower()} tone.]"
    if ats_optimise:
        jd_with_tone += "\n\n[ATS instruction: maximize keyword match with the job description.]"

    result_queue: queue.Queue = queue.Queue()
    task_outputs: dict[int, str] = {}
    completed_indices: set[int] = set()
    log_lines: list[str] = []

    def task_callback(task_output):
        task_name = _extract_task_name(task_output)
        if task_name is None:
            return
        idx = TASK_NAME_TO_INDEX[task_name]
        task_outputs[idx] = getattr(task_output, "raw", None) or str(task_output)
        if idx not in completed_indices:
            completed_indices.add(idx)
            log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] Completed: {AGENT_LABELS[idx]}")
            result_queue.put(("task", idx))

    def run_crew():
        try:
            crew = ResumeCrew(step_callback=task_callback)
            crew.crew().kickoff(
                inputs={
                    "job_description": jd_with_tone,
                    "candidate_resume": candidate_resume,
                    "company_name": (company_name or "").strip(),
                    "company_website": (company_website or "").strip(),
                    "generate_cover_letter": "yes" if generate_cover_letter else "no",
                }
            )
            result_queue.put(("done", None))
        except Exception as exc:
            import traceback
            result_queue.put(("error", f"{exc}\n{traceback.format_exc()}"))

    thread = threading.Thread(target=run_crew, daemon=True)
    thread.start()

    while True:
        event_type, payload = result_queue.get()

        if event_type == "error":
            log_lines.append(f"Pipeline error: {payload}")
            yield (
                _status_html(len(completed_indices)),
                "\n".join(log_lines),
                task_outputs.get(3, ""),
                task_outputs.get(4, ""),
                task_outputs.get(5, ""),
                None,
                None,
            )
            return

        if event_type == "task":
            yield (
                _status_html(len(completed_indices)),
                "\n".join(log_lines),
                task_outputs.get(3, ""),
                task_outputs.get(4, ""),
                task_outputs.get(5, ""),
                None,
                None,
            )

        if event_type == "done":
            break

    resume_md = task_outputs.get(3, "")
    cover_letter_md = task_outputs.get(4, "")
    qa_md = task_outputs.get(5, "")
    resume_docx_path = None
    cover_letter_docx_path = None

    try:
        if resume_md:
            resume_docx_path = markdown_to_docx(resume_md, "tailored_resume.docx")
    except Exception as exc:
        log_lines.append(f"Resume DOCX export failed: {exc}")

    try:
        if cover_letter_md and cover_letter_md.strip() != "COVER LETTER SKIPPED":
            cover_letter_docx_path = markdown_to_docx(cover_letter_md, "cover_letter.docx")
    except Exception as exc:
        log_lines.append(f"Cover letter DOCX export failed: {exc}")

    log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] Pipeline complete.")
    yield (
        _status_html(len(AGENT_LABELS)),
        "\n".join(log_lines),
        resume_md,
        cover_letter_md,
        qa_md,
        resume_docx_path,
        cover_letter_docx_path,
    )


def _status_html(completed: int) -> str:
    items = []
    for i, label in enumerate(AGENT_LABELS):
        if i < completed:
            dot_color, bg, text_color, suffix = "#1D9E75", "#E1F5EE", "#085041", "done"
        elif i == completed:
            dot_color, bg, text_color, suffix = "#378ADD", "#E6F1FB", "#0C447C", "running..."
        else:
            dot_color, bg, text_color, suffix = "#B4B2A9", "transparent", "#888780", "waiting"
        items.append(
            f"<div style='display:flex;align-items:center;gap:8px;padding:6px 10px;"
            f"background:{bg};border-radius:8px;margin-bottom:4px;'>"
            f"<div style='width:8px;height:8px;border-radius:50%;background:{dot_color};flex-shrink:0;'></div>"
            f"<span style='flex:1;font-size:13px;font-weight:500;color:{text_color};'>{label}</span>"
            f"<span style='font-size:12px;color:{text_color};'>{suffix}</span></div>"
        )
    header = (
        f"<div style='font-size:13px;font-weight:500;margin-bottom:8px;'>"
        f"Completed {completed} of {len(AGENT_LABELS)} tasks</div>"
    )
    return f"<div style='font-family:sans-serif;'>{header}{''.join(items)}</div>"


_DESCRIPTION = """\
Upload your resume (PDF or DOCX) and paste a job description.
Six specialised AI agents research the company, analyse the role, and produce a
tailored resume, personalised cover letter, and QA report — all downloadable as Word documents.
"""

with gr.Blocks(title="Resume & Cover Letter Tailor", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# Resume & Cover Letter Tailor")
    gr.Markdown(_DESCRIPTION)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Your resume")
            resume_file = gr.File(
                label="Upload PDF or DOCX (optional)",
                file_types=[".pdf", ".docx", ".doc"],
            )
            resume_text = gr.Textbox(
                label="Or paste resume text",
                placeholder=PLACEHOLDER_RESUME,
                lines=10,
                max_lines=20,
            )

            gr.Markdown("### Target job")
            job_description = gr.Textbox(
                label="Paste the full job description",
                placeholder=PLACEHOLDER_JD,
                lines=10,
                max_lines=20,
            )

            gr.Markdown("### Company")
            company_name = gr.Textbox(label="Company name", placeholder="e.g. Stripe")
            company_website = gr.Textbox(
                label="Company website (optional)",
                placeholder="https://stripe.com",
            )
            generate_cover_letter = gr.Checkbox(label="Generate cover letter", value=True)

            gr.Markdown("### Options")
            tone = gr.Dropdown(
                choices=["Professional", "Conversational", "Technical", "Executive"],
                value="Professional",
                label="Tone",
            )
            ats_optimise = gr.Checkbox(label="Optimise for ATS keywords", value=True)
            run_btn = gr.Button("Run pipeline", variant="primary", size="lg")

        with gr.Column(scale=1):
            status = gr.HTML(value=_status_html(0), label="Pipeline status")
            logs = gr.Textbox(label="Execution log", lines=10, interactive=False)
            resume_download = gr.File(label="Download tailored resume (.docx)")
            cover_letter_download = gr.File(label="Download cover letter (.docx)")

    with gr.Tabs():
        with gr.TabItem("Tailored resume"):
            resume_output = gr.Markdown()
        with gr.TabItem("Cover letter"):
            cover_letter_output = gr.Markdown()
        with gr.TabItem("QA review"):
            qa_output = gr.Markdown()

    run_btn.click(
        fn=run_pipeline,
        inputs=[
            resume_file,
            resume_text,
            job_description,
            tone,
            ats_optimise,
            company_name,
            company_website,
            generate_cover_letter,
        ],
        outputs=[
            status,
            logs,
            resume_output,
            cover_letter_output,
            qa_output,
            resume_download,
            cover_letter_download,
        ],
    )


if __name__ == "__main__":
    demo.launch()
