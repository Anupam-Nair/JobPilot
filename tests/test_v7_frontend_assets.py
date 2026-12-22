from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class JobPilotV7FrontendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
        cls.worker = (ROOT / "worker" / "worker.js").read_text(encoding="utf-8")
        cls.matcher = (ROOT / "site" / "matcher.js").read_text(encoding="utf-8")
        cls.discovery_workflow = (ROOT / ".github" / "workflows" / "discover.yml").read_text(encoding="utf-8")

    def test_dashboard_has_core_v7_controls(self):
        for text in (
            "Run new search", "Refresh data", "Candidate profile", "Cloud controls",
            "LinkedIn Jobs", "Naukri", "Indeed India", "Add a job manually",
            "Interview prep", "Recruiter message", "Application performance",
            "Save-to-JobPilot bookmarklet", "Export applications as CSV", "All role families",
        ):
            with self.subTest(text=text):
                self.assertIn(text, self.html)

    def test_dashboard_script_references_existing_elements(self):
        ids = set(re.findall(r'\bid="([^"]+)"', self.html))
        refs = set(re.findall(r"\$\('([^']+)'\)", self.html))
        self.assertFalse(refs - ids, f"Missing dashboard element IDs: {sorted(refs - ids)}")

    def test_worker_keeps_github_token_server_side_and_requires_shared_secret(self):
        self.assertIn("env.GITHUB_TOKEN", self.worker)
        self.assertIn("X-JobPilot-Secret", self.worker)
        self.assertIn("ALLOWED_ORIGIN", self.worker)
        self.assertNotIn("ghp_", self.worker)

    def test_worker_supports_dispatch_status_and_encrypted_backup(self):
        for endpoint in ("/trigger", "/status", "/backup"):
            with self.subTest(endpoint=endpoint):
                self.assertIn(endpoint, self.worker)
        self.assertIn("JOBPILOT_KV", self.worker)

    def test_dashboard_loads_local_matching_engine_and_import_tools(self):
        self.assertIn('<script src="matcher.js"></script>', self.html)
        self.assertIn("consumeQuickImport", self.html)
        self.assertIn("buildBookmarklet", self.html)
        self.assertIn("roleGroupFilter", self.html)
        self.assertIn("exportApplicationsCSV", self.html)
        self.assertIn("window.JobPilotMatcher.personalized", self.html)

    def test_matcher_is_local_and_has_no_network_calls(self):
        self.assertIn("function personalized(job, profile", self.matcher)
        self.assertIn("salaryMonthlyINR", self.matcher)
        self.assertIn("degreeRequirement", self.matcher)
        self.assertNotIn("fetch(", self.matcher)
        self.assertNotIn("XMLHttpRequest", self.matcher)

    def test_discovery_workflow_runs_on_relevant_pushes_and_node_tests(self):
        self.assertIn("  push:", self.discovery_workflow)
        self.assertIn("node tests/test_matcher.cjs", self.discovery_workflow)

    def test_worker_includes_dispatch_timestamp_for_new_run_polling(self):
        self.assertIn("queued_at: queuedAt", self.worker)


if __name__ == "__main__":
    unittest.main()
