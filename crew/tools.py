import re
from typing import Type
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

try:
    from ddgs import DDGS
except ImportError:
    try:
        from duckduckgo_search import DDGS  # type: ignore
    except ImportError:
        DDGS = None  # type: ignore


class ResumeParserInput(BaseModel):
    resume_text: str = Field(..., description="The raw plain-text content of the candidate's resume.")


class CompanyResearchInput(BaseModel):
    company_name: str = Field(..., description="Target company name.")
    company_website: str = Field("", description="Optional website hint or official company URL.")


class ResumeParserTool(BaseTool):
    name: str = "Resume section parser"
    description: str = (
        "Parses raw resume text into structured sections: Contact, Summary, Experience, Education, "
        "Skills, Projects, Certifications, and Other."
    )
    args_schema: Type[BaseModel] = ResumeParserInput

    _HEADER_MAP = {
        "summary": ["summary", "profile", "about", "objective", "professional summary", "academic profile"],
        "experience": ["experience", "work history", "employment", "career", "career history", "professional experience"],
        "education": ["education", "academic background", "qualifications"],
        "skills": ["skills", "technical skills", "core competencies", "technologies", "strengths and skills", "areas of expertise", "research interests"],
        "projects": ["projects", "portfolio", "side projects"],
        "certifications": ["certifications", "certificates", "licenses"],
        "other": ["publications", "presentations", "community involvement", "honors & awards", "honours & awards", "professional development"],
    }

    def _run(self, resume_text: str) -> str:
        if not resume_text or not resume_text.strip():
            return ""

        lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
        sections: dict[str, list[str]] = {k: [] for k in ["contact", "summary", "experience", "education", "skills", "projects", "certifications", "other"]}
        current_section = "contact"

        for line in lines:
            normalized = re.sub(r"[^a-zA-Z& ]", "", line).strip().lower()
            matched_section = None
            for section, keywords in self._HEADER_MAP.items():
                if normalized in keywords:
                    matched_section = section
                    break
            if matched_section:
                current_section = matched_section
                continue
            sections[current_section].append(line)

        output_parts = []
        for section in ["contact", "summary", "experience", "education", "skills", "projects", "certifications", "other"]:
            content = sections[section]
            if content:
                output_parts.append(f"## {section.title()}\n" + "\n".join(content))
        return "\n\n".join(output_parts).strip() or resume_text


class CompanyResearchTool(BaseTool):
    name: str = "Company web researcher"
    description: str = (
        "Searches the public web for company information, identifies likely official sources, "
        "fetches key pages, and returns a compact research pack for application writing."
    )
    args_schema: Type[BaseModel] = CompanyResearchInput

    def _run(self, company_name: str, company_website: str = "") -> str:
        company_name = (company_name or "").strip()
        company_website = (company_website or "").strip()
        if not company_name:
            return "Company research skipped because no company name was provided."

        if DDGS is None:
            return (
                "Company research tool is unavailable because no search package is installed. "
                "Install `ddgs` (preferred) or `duckduckgo-search`."
            )

        queries = [
            f"{company_name} official website",
            f"{company_name} about mission values",
            f"{company_name} products services",
            f"{company_name} careers",
            f"{company_name} recent news",
        ]

        collected: list[dict] = []
        seen_urls: set[str] = set()
        with DDGS() as ddgs:
            for query in queries:
                try:
                    for item in ddgs.text(query, max_results=4):
                        url = (item.get("href") or item.get("url") or "").strip()
                        if not url or url in seen_urls:
                            continue
                        seen_urls.add(url)
                        collected.append(
                            {
                                "query": query,
                                "title": (item.get("title") or "").strip(),
                                "url": url,
                                "body": (item.get("body") or "").strip(),
                            }
                        )
                except Exception:
                    continue

        if company_website:
            normalized_hint = self._normalize_url(company_website)
            if normalized_hint and normalized_hint not in seen_urls:
                collected.insert(0, {"query": "website hint", "title": company_name, "url": normalized_hint, "body": "User-provided website hint."})
                seen_urls.add(normalized_hint)

        ranked = self._rank_results(company_name, company_website, collected)[:6]
        fetched_pages = []
        for item in ranked[:4]:
            page_text = self._fetch_page_text(item["url"])
            if page_text:
                fetched_pages.append({"url": item["url"], "title": item["title"], "text": page_text})

        lines = [f"# Company Research Pack: {company_name}", "", "## Search Results"]
        for item in ranked:
            lines.extend([
                f"- **{item['title'] or item['url']}**",
                f"  - Query: {item['query']}",
                f"  - URL: {item['url']}",
                f"  - Snippet: {item['body'] or 'No snippet available.'}",
            ])

        if fetched_pages:
            lines.extend(["", "## Extracted Website Content"])
            for page in fetched_pages:
                lines.extend([
                    f"### {page['title'] or page['url']}",
                    f"Source: {page['url']}",
                    page["text"],
                    "",
                ])
        else:
            lines.extend(["", "## Extracted Website Content", "No page content could be fetched."])

        return "\n".join(lines).strip()

    def _rank_results(self, company_name: str, company_website: str, results: list[dict]) -> list[dict]:
        preferred_domain = urlparse(self._normalize_url(company_website)).netloc.lower() if company_website else ""
        company_tokens = {t.lower() for t in re.findall(r"[a-zA-Z0-9]+", company_name) if len(t) > 2}

        def score(item: dict) -> tuple:
            url = item.get("url", "")
            domain = urlparse(url).netloc.lower()
            title = (item.get("title") or "").lower()
            body = (item.get("body") or "").lower()
            s = 0
            if preferred_domain and preferred_domain in domain:
                s += 50
            if any(tok in domain for tok in company_tokens):
                s += 20
            if "official" in title or "official" in body:
                s += 10
            if any(x in url.lower() for x in ["/about", "/careers", "/company", "/news", "/blog"]):
                s += 5
            if any(bad in domain for bad in ["linkedin.com", "facebook.com", "instagram.com", "x.com"]):
                s -= 5
            return (-s, len(url))

        return sorted(results, key=score)

    def _normalize_url(self, url: str) -> str:
        if not url:
            return ""
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url

    def _fetch_page_text(self, url: str) -> str:
        try:
            resp = requests.get(
                url,
                timeout=12,
                headers={"User-Agent": "Mozilla/5.0 (compatible; ResumeCrewBot/1.0)"},
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "noscript", "svg"]):
                tag.decompose()
            main = soup.find("main") or soup.find("article") or soup.body
            text = main.get_text("\n", strip=True) if main else soup.get_text("\n", strip=True)
            text = re.sub(r"\n{2,}", "\n", text)
            return text[:3500]
        except Exception:
            return ""
