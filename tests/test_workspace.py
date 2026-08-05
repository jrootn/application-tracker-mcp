from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from application_tracker_mcp.analysis import analyse_fit
from application_tracker_mcp.documents import create_interview_brief, render_latex_bundle
from application_tracker_mcp.workspace import ApplicationStore, safe_join


class ApplicationStoreTests(unittest.TestCase):
    def test_create_update_and_list_application(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = ApplicationStore(Path(directory))
            record = store.create(
                company="Example Systems",
                role_title="Applied ML Engineer",
                job_description="Python and PyTorch required.",
                tags=["ml", "example"],
            )
            updated = store.update_status(record["application_id"], "interview", "First call booked")
            self.assertEqual(updated["status"], "interview")
            self.assertEqual(store.list("interview")[0]["company"], "Example Systems")

    def test_safe_join_rejects_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                safe_join(Path(directory), "../outside.json")


class DraftingTests(unittest.TestCase):
    def test_analysis_and_drafts_stay_factual(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile = {
                "name": "Alex Morgan",
                "skills": ["Python", "PyTorch", "Docker"],
                "evidence": ["Built a model-serving API for vision."],
                "experience": [],
            }
            result = analyse_fit(profile, "We need Python and PyTorch skills.")
            self.assertEqual(result["matched_skills"], ["Python", "PyTorch"])
            artifacts = render_latex_bundle(
                output_dir=root,
                profile=profile,
                company="Example Systems",
                role_title="ML Engineer",
                tailoring_brief="Use verified examples only.",
            )
            self.assertTrue((root / artifacts["cv_draft"]).exists())
            interview = create_interview_brief(
                output_dir=root,
                company="Example Systems",
                role_title="ML Engineer",
                highlights=["Built a verified model-serving API."],
            )
            self.assertTrue((root / interview).exists())


if __name__ == "__main__":
    unittest.main()
