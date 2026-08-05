"""Generate safe LaTeX starter documents and interview-brief scaffolding."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any


def latex_escape(value: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in value)


def render_latex_bundle(
    *,
    output_dir: Path,
    profile: dict[str, Any],
    company: str,
    role_title: str,
    tailoring_brief: str,
) -> dict[str, str]:
    """Render generic editable TeX starters from a private local profile."""

    output_dir.mkdir(parents=True, exist_ok=True)
    name = latex_escape(str(profile.get("name", "YOUR NAME")))
    contact = profile.get("contact", {}) if isinstance(profile.get("contact"), dict) else {}
    email = latex_escape(str(contact.get("email", "email@example.com")))
    location = latex_escape(str(contact.get("location", "City, Country")))
    summary = latex_escape(str(profile.get("summary", "Replace this with a factual role-specific summary.")))
    skills = [latex_escape(str(item)) for item in profile.get("skills", [])]
    experience = profile.get("experience", [])
    if not isinstance(experience, list):
        experience = []
    experience_tex = "\n".join(_experience_block(item) for item in experience) or r"\item Replace with factual experience."
    skills_tex = ", ".join(skills) or "Replace with declared skills"
    company_tex = latex_escape(company)
    role_tex = latex_escape(role_title)

    cv = rf"""\documentclass[10pt,a4paper]{{article}}
\usepackage[margin=1.7cm]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{enumitem}}
\usepackage[hidelinks]{{hyperref}}
\pagestyle{{empty}}
\setlist[itemize]{{leftmargin=*,nosep}}
\begin{{document}}
\begin{{center}}
{{\LARGE \textbf{{{name}}}}}\\
{location} \quad | \quad \href{{mailto:{email}}}{{{email}}}
\end{{center}}
\section*{{Profile}}
{summary}
\section*{{Skills}}
{skills_tex}
\section*{{Experience}}
\begin{{itemize}}
{experience_tex}
\end{{itemize}}
\section*{{Tailoring note for {company_tex} — {role_tex}}}
Use the private tailoring brief to edit this CV. Preserve factual accuracy; remove any unsupported claim.
\end{{document}}
"""
    cover_letter = rf"""\documentclass[11pt,a4paper]{{article}}
\usepackage[margin=2.2cm]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{parskip}}
\pagestyle{{empty}}
\begin{{document}}
{name}\\
{location}\\
{email}

\vspace{{1em}}
{company_tex}

\textbf{{Re: {role_tex}}}

Dear Hiring Team,

% Draft this body from the private tailoring brief. State only evidence that is true.
I am applying for the {role_tex} role. [Explain the specific problem, relevant evidence, and why this role.]

[Give one or two concrete, factual examples of relevant work and results.]

[Close with availability and a request to discuss the role.]

Sincerely,\\
{name}
\end{{document}}
"""
    brief = "# Tailoring brief\n\n" + tailoring_brief.strip() + "\n\n## Fact check\n- Edit generated text before use.\n- Do not claim a skill, metric, employer, or outcome not supported by the private profile.\n"
    artifacts = {
        "cv_draft": "cv_draft.tex",
        "cover_letter_draft": "cover_letter_draft.tex",
        "tailoring_brief": "tailoring_brief.md",
    }
    content_by_filename = {
        artifacts["cv_draft"]: cv,
        artifacts["cover_letter_draft"]: cover_letter,
        artifacts["tailoring_brief"]: brief,
    }
    for filename, content in content_by_filename.items():
        (output_dir / filename).write_text(content, encoding="utf-8")
    return artifacts


def create_interview_brief(*, output_dir: Path, company: str, role_title: str, highlights: list[str]) -> str:
    output_dir.mkdir(parents=True, exist_ok=True)
    bullets = "\n".join(f"- {item}" for item in highlights) or "- Add factual highlights from the private profile."
    content = f"""# Interview brief: {company} — {role_title}

## Evidence to use

{bullets}

## Questions to rehearse

1. Why this role and this company?
2. Which past project best proves you can do this work?
3. What was a difficult failure or trade-off, and what did you learn?
4. How would you approach the first 30 days?
5. Which questions would you ask the hiring manager?

## Fact-check rule

Use concrete, truthful examples. Do not invent technical experience, metrics, customer impact, or qualifications.
"""
    filename = "interview_brief.md"
    (output_dir / filename).write_text(content, encoding="utf-8")
    return filename


def compile_tex(tex_path: Path) -> dict[str, str]:
    """Compile a local TeX file using Tectonic without invoking a shell."""

    if tex_path.suffix != ".tex" or not tex_path.is_file():
        raise ValueError("tex_path must point to an existing .tex file.")
    tectonic = shutil.which("tectonic")
    if not tectonic:
        raise RuntimeError("Tectonic is not on PATH. Install it locally or compile the generated .tex file yourself.")
    result = subprocess.run(
        [tectonic, "-X", "compile", tex_path.name],
        cwd=tex_path.parent,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    pdf_path = tex_path.with_suffix(".pdf")
    if result.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Tectonic compilation failed:\n{result.stderr[-4000:]}")
    return {"pdf": pdf_path.name, "compiler_output": result.stdout[-1000:]}


def _experience_block(item: Any) -> str:
    if not isinstance(item, dict):
        return rf"\item {latex_escape(str(item))}"
    role = latex_escape(str(item.get("role", "Role")))
    company = latex_escape(str(item.get("company", "Company")))
    dates = latex_escape(str(item.get("dates", "Dates")))
    bullets = item.get("bullets", [])
    if not isinstance(bullets, list):
        bullets = [str(bullets)]
    details = " ".join(latex_escape(str(bullet)) for bullet in bullets)
    return rf"\item \textbf{{{role}}}, {company} ({dates}). {details}"
