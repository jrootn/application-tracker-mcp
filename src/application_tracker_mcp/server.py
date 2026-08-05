"""MCP wiring for the privacy-first application tracker."""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server import MCPServer

from .analysis import analyse_fit
from .documents import compile_tex, create_interview_brief, render_latex_bundle
from .job_sources import discover_public_jobs as fetch_public_jobs
from .workspace import ALLOWED_STATUSES, ApplicationStore


def private_root() -> Path:
    """Return the user-controlled local data directory, never the package source tree."""

    return Path(os.environ.get("APPLICATION_TRACKER_ROOT", "./application-tracker-data"))


def get_store() -> ApplicationStore:
    return ApplicationStore(private_root())


mcp = MCPServer(
    "Application Tracker MCP",
    instructions=(
        "Keep applicant data private and factual. Use this server for local tracking, "
        "draft scaffolding, interview preparation, and public job-board discovery. "
        "Never invent qualifications or automatically submit an application."
    ),
)


@mcp.tool()
def create_application(
    company: str,
    role_title: str,
    job_description: str,
    source_url: str = "",
    location: str = "",
    work_mode: str = "",
    tags: list[str] | None = None,
) -> dict:
    """Create a private application record and save its job description locally."""

    return get_store().create(
        company=company,
        role_title=role_title,
        job_description=job_description,
        source_url=source_url,
        location=location,
        work_mode=work_mode,
        tags=tags,
    )


@mcp.tool()
def list_applications(status: str = "") -> list[dict]:
    """List private application records, optionally filtered by their status."""

    if status and status not in ALLOWED_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(sorted(ALLOWED_STATUSES))}")
    return get_store().list(status or None)


@mcp.tool()
def update_application_status(application_id: str, status: str, notes: str = "") -> dict:
    """Update one application status and optional private notes."""

    return get_store().update_status(application_id, status, notes)


@mcp.tool()
def analyse_application_fit(application_id: str, profile_json_path: str) -> dict:
    """Compare a private JSON profile to the saved job description without inventing claims."""

    store = get_store()
    return analyse_fit(store.load_json_file(profile_json_path), store.read_job_description(application_id))


@mcp.tool()
def render_application_drafts(application_id: str, profile_json_path: str, tailoring_brief: str) -> dict:
    """Write editable LaTeX CV/cover-letter starters and a factual tailoring brief locally."""

    store = get_store()
    record = store.get(application_id)
    files = render_latex_bundle(
        output_dir=store.application_dir(application_id),
        profile=store.load_json_file(profile_json_path),
        company=record["company"],
        role_title=record["role_title"],
        tailoring_brief=tailoring_brief,
    )
    for label, filename in files.items():
        store.add_artifact(application_id, label, filename)
    return {"application_id": application_id, "artifacts": files, "warning": "Review every claim before sending."}


@mcp.tool()
def create_interview_prep(application_id: str, factual_highlights: list[str]) -> dict:
    """Create a private interview-preparation scaffold from factual highlights."""

    store = get_store()
    record = store.get(application_id)
    filename = create_interview_brief(
        output_dir=store.application_dir(application_id),
        company=record["company"],
        role_title=record["role_title"],
        highlights=factual_highlights,
    )
    store.add_artifact(application_id, "interview_brief", filename)
    return {"application_id": application_id, "artifact": filename}


@mcp.tool()
def compile_application_tex(application_id: str, tex_filename: str) -> dict:
    """Compile a generated local .tex artifact with Tectonic; no shell command is used."""

    store = get_store()
    path = store.application_dir(application_id) / tex_filename
    result = compile_tex(path)
    store.add_artifact(application_id, "compiled_pdf", result["pdf"])
    return result


@mcp.tool()
def discover_public_jobs(provider: str, board: str, location_contains: str = "", limit: int = 20) -> list[dict[str, str]]:
    """Discover listed jobs from a public Greenhouse, Lever, or Ashby API board.

    This does not log in, bypass restrictions, scrape LinkedIn, or auto-apply.
    """

    return fetch_public_jobs(provider, board, location_contains, limit)


def main() -> None:
    """Run the server over the standard local stdio MCP transport."""

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
