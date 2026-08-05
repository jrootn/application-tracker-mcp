"""Local, path-safe storage for application records.

The server deliberately stores user data outside the source repository. Callers
choose a private workspace through APPLICATION_TRACKER_ROOT.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


ALLOWED_STATUSES = {
    "drafting",
    "ready_to_apply",
    "applied",
    "follow_up",
    "interview",
    "offer",
    "rejected",
    "closed",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return re.sub(r"_+", "_", value).strip("_")[:80] or "application"


def safe_join(root: Path, relative_path: str | Path) -> Path:
    """Resolve a user-supplied relative path without allowing path traversal."""

    candidate = Path(relative_path)
    if candidate.is_absolute():
        raise ValueError("Only paths relative to APPLICATION_TRACKER_ROOT are allowed.")
    root = root.resolve()
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Path escapes APPLICATION_TRACKER_ROOT.")
    return resolved


class ApplicationStore:
    """A small JSON-on-disk store; easy to inspect, back up, and keep private."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.applications_dir = self.root / "applications"
        self.applications_dir.mkdir(parents=True, exist_ok=True)

    def application_dir(self, application_id: str) -> Path:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", application_id) or ".." in application_id:
            raise ValueError("application_id must use lowercase letters, digits, underscores, or hyphens.")
        return self.applications_dir / application_id

    def create(
        self,
        *,
        company: str,
        role_title: str,
        job_description: str,
        source_url: str = "",
        location: str = "",
        work_mode: str = "",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        application_id = f"{date.today().isoformat()}_{slugify(company)}_{slugify(role_title)}"
        folder = self.application_dir(application_id)
        suffix = 2
        while folder.exists():
            folder = self.application_dir(f"{application_id}_{suffix}")
            suffix += 1
        folder.mkdir(parents=True)
        record = {
            "application_id": folder.name,
            "company": company.strip(),
            "role_title": role_title.strip(),
            "location": location.strip(),
            "work_mode": work_mode.strip(),
            "source_url": source_url.strip(),
            "status": "drafting",
            "tags": sorted({tag.strip() for tag in tags or [] if tag.strip()}),
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "notes": "",
            "artifacts": {},
        }
        self._write_json(folder / "application.json", record)
        (folder / "job_description.md").write_text(job_description.strip() + "\n", encoding="utf-8")
        return record

    def get(self, application_id: str) -> dict[str, Any]:
        path = self.application_dir(application_id) / "application.json"
        if not path.exists():
            raise ValueError(f"Unknown application: {application_id}")
        return self._read_json(path)

    def list(self, status: str | None = None) -> list[dict[str, Any]]:
        records = []
        for path in sorted(self.applications_dir.glob("*/application.json"), reverse=True):
            record = self._read_json(path)
            if status is None or record.get("status") == status:
                records.append(record)
        return records

    def update_status(self, application_id: str, status: str, notes: str | None = None) -> dict[str, Any]:
        if status not in ALLOWED_STATUSES:
            raise ValueError(f"status must be one of: {', '.join(sorted(ALLOWED_STATUSES))}")
        record = self.get(application_id)
        record["status"] = status
        if notes is not None:
            record["notes"] = notes.strip()
        record["updated_at"] = utc_now()
        self._write_json(self.application_dir(application_id) / "application.json", record)
        return record

    def add_artifact(self, application_id: str, label: str, filename: str) -> dict[str, Any]:
        record = self.get(application_id)
        record.setdefault("artifacts", {})[label] = filename
        record["updated_at"] = utc_now()
        self._write_json(self.application_dir(application_id) / "application.json", record)
        return record

    def read_job_description(self, application_id: str) -> str:
        path = self.application_dir(application_id) / "job_description.md"
        return path.read_text(encoding="utf-8")

    def load_json_file(self, relative_path: str) -> dict[str, Any]:
        path = safe_join(self.root, relative_path)
        if not path.exists():
            raise ValueError(f"Profile file does not exist: {relative_path}")
        return self._read_json(path)

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in {path.name}: {exc.msg}") from exc

    @staticmethod
    def _write_json(path: Path, value: dict[str, Any]) -> None:
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
