"""CrewAI crew definition for resume + cover letter generation."""

import os
from typing import Any, Callable, Optional

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task

from .tools import CompanyResearchTool, ResumeParserTool


def _build_llm(model_name: str | None = None) -> LLM:
    model = model_name or os.getenv("MODEL", "gpt-4o-mini")
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return LLM(model=model, api_key=api_key, temperature=0.2)
    return LLM(model=model, temperature=0.2)


@CrewBase
class ResumeCrew:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self, step_callback: Optional[Callable[[Any], None]] = None, user_id=None):
        self._task_callback = step_callback
        self.user_id = user_id
        self._resume_parser = ResumeParserTool()
        self._company_researcher = CompanyResearchTool()

    @agent
    def company_researcher(self) -> Agent:
        return Agent(
            config=self.agents_config["company_researcher"],
            llm=_build_llm(self.agents_config["company_researcher"].get("llm")),
            tools=[self._company_researcher],
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def jd_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["jd_analyst"],
            llm=_build_llm(self.agents_config["jd_analyst"].get("llm")),
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def resume_strategist(self) -> Agent:
        return Agent(
            config=self.agents_config["resume_strategist"],
            llm=_build_llm(self.agents_config["resume_strategist"].get("llm")),
            tools=[self._resume_parser],
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def resume_writer(self) -> Agent:
        return Agent(
            config=self.agents_config["resume_writer"],
            llm=_build_llm(self.agents_config["resume_writer"].get("llm")),
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def cover_letter_writer(self) -> Agent:
        return Agent(
            config=self.agents_config["cover_letter_writer"],
            llm=_build_llm(self.agents_config["cover_letter_writer"].get("llm")),
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def qa_reviewer(self) -> Agent:
        return Agent(
            config=self.agents_config["qa_reviewer"],
            llm=_build_llm(self.agents_config["qa_reviewer"].get("llm")),
            verbose=True,
            allow_delegation=False,
        )

    @task
    def research_company(self) -> Task:
        return Task(config=self.tasks_config["research_company"])

    @task
    def analyse_jd(self) -> Task:
        return Task(config=self.tasks_config["analyse_jd"])

    @task
    def build_strategy(self) -> Task:
        return Task(config=self.tasks_config["build_strategy"])

    @task
    def write_resume(self) -> Task:
        return Task(config=self.tasks_config["write_resume"])

    @task
    def write_cover_letter(self) -> Task:
        return Task(config=self.tasks_config["write_cover_letter"])

    @task
    def qa_review(self) -> Task:
        return Task(config=self.tasks_config["qa_review"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            task_callback=self._task_callback,
        )
