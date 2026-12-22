import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from jobpilot.discovery import (  # noqa: E402
    deduplicate, infer_remote_status, normalize_job, parse_arbeitnow, parse_greenhouse, parse_himalayas, parse_jobicy, parse_lever, parse_remoteok,
    parse_wwr, salary_monthly_inr, screen_job,
)
from jobpilot.discovery import load_settings  # noqa: E402


class JobPilotDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = load_settings()

    def sample(self, **overrides):
        base = dict(
            source="Fixture", title="Junior Python Automation Engineer", company="Example Robotics",
            location="Remote - India", description="Entry-level role. Python, robotics and automation. Full-time. 1 year experience.",
            url="https://example.com/jobs/1", apply_url="https://example.com/jobs/1",
            posted_at=datetime.now(timezone.utc).isoformat(), employment_type="Full-time",
            remote_status="yes", remote_scope="India", salary="INR 3.6 LPA", tags=["Python", "Robotics"],
        )
        base.update(overrides)
        return normalize_job(**base)

    def test_salary_k_suffix_to_monthly(self):
        value, basis = salary_monthly_inr("₹30k - ₹40k per month")
        self.assertAlmostEqual(value, 30000)
        self.assertEqual(basis, "INR per month")

    def test_salary_annual_inr_to_monthly(self):
        value, basis = salary_monthly_inr("INR 360000 - 480000 per year")
        self.assertAlmostEqual(value, 30000)
        self.assertIn("annual", basis)

    def test_salary_lpa_to_monthly(self):
        value, basis = salary_monthly_inr("INR 3.6 LPA")
        self.assertAlmostEqual(value, 30000)
        self.assertIn("LPA", basis)

    def test_salary_below_floor_is_excluded(self):
        job = self.sample(salary="₹15,000 per month")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")
        self.assertTrue(any("below" in x for x in screened["exclusions"]))

    def test_missing_salary_is_review_not_auto_rejected(self):
        job = self.sample(salary="")
        screened = screen_job(job, self.settings)
        self.assertNotEqual(screened["eligibility"], "excluded")
        self.assertIn("Salary is undisclosed", " ".join(screened["flags"]))

    def test_region_restriction_is_excluded(self):
        job = self.sample(location="Remote - United States only", remote_scope="US only")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_india_exclusion_overrides_generic_india_mention(self):
        job = self.sample(description="Our team has an office in India, but we cannot hire applicants working from India for this role.")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_cad_keyword_does_not_match_academy(self):
        from jobpilot.discovery import _contains
        self.assertEqual(_contains("Remote learning academy program", ["cad"]), [])

    def test_hybrid_role_is_excluded(self):
        job = self.sample(remote_status="no", location="Hybrid - Kochi", remote_scope="Hybrid")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_language_and_sales_roles_are_excluded(self):
        job = self.sample(title="Remote Language Translator", description="Translation and localization project")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_degree_preferred_but_not_required_is_not_auto_rejected(self):
        job = self.sample(description="Bachelor's degree preferred but not required. Python and CAD skills.")
        screened = screen_job(job, self.settings)
        self.assertNotIn("excluded", screened["eligibility"])

    def test_mandatory_degree_is_excluded(self):
        job = self.sample(description="Bachelor's degree required. Python and CAD skills.")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_sales_title_is_excluded(self):
        job = self.sample(title="Sales Engineer")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_experience_range_upper_bound_is_checked(self):
        job = self.sample(description="Requires 2-5 years of experience in CAD and SolidWorks.")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_minimum_of_four_years_is_excluded(self):
        job = self.sample(description="Minimum of 4 years experience in engineering required.")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_senior_role_is_excluded(self):
        job = self.sample(title="Senior Mechanical Engineer", description="Requires 7 years experience")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_remote_scope_limited_to_us_is_excluded(self):
        job = self.sample(location="Remote", remote_scope="United States only")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_remote_unknown_stays_for_manual_review(self):
        job = self.sample(remote_status="unknown", remote_scope="Remote")
        screened = screen_job(job, self.settings)
        self.assertEqual(screened["eligibility"], "review")

    def test_deduplication_by_source_url(self):
        one = self.sample()
        two = self.sample(source="Another source")
        self.assertEqual(len(deduplicate([one, two])), 1)

    def test_remoteok_parser(self):
        jobs = parse_remoteok([{"id":1,"position":"Python Engineer","company":"Acme","url":"https://remoteok.com/remote-jobs/1","epoch":1790000000,"tags":["python"],"description":"Remote work"}])
        self.assertEqual(len(jobs),1)
        self.assertEqual(jobs[0]["remote_status"],"yes")

    def test_arbeitnow_parser(self):
        jobs = parse_arbeitnow({"data":[{"title":"CAD Engineer","company_name":"Acme","remote":True,"url":"https://www.arbeitnow.com/jobs/1","created_at":1790000000,"description":"SolidWorks"}]})
        self.assertEqual(len(jobs),1)
        self.assertEqual(jobs[0]["source"],"Arbeitnow")

    def test_himalayas_uses_current_schema_and_application_link(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Python QA Engineer", "companyName": "Acme", "companySlug": "acme",
            "guid": "python-qa-engineer-abc123",
            "applicationLink": "https://employer.example/apply/1",
            "locationRestrictions": ["India"], "timezoneRestrictions": [],
            "isRemote": True, "description": "Python QA",
        }]})
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["apply_url"], "https://employer.example/apply/1")
        self.assertEqual(jobs[0]["url"], "https://himalayas.app/companies/acme/jobs/python-qa-engineer-abc123")
        self.assertEqual(jobs[0]["source"], "Himalayas")

    def test_himalayas_current_schema_salary_and_region(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Entry-level CAD Engineer", "companyName": "Acme", "companySlug": "acme",
            "guid": "entry-level-cad-engineer-abc123",
            "applicationLink": "https://employer.example/apply/abc",
            "locationRestrictions": ["United States"], "timezoneRestrictions": [],
            "employmentType": "Full Time", "minSalary": 50000, "maxSalary": 60000,
            "currency": "USD", "salaryPeriod": "annual", "description": "SolidWorks and CAD",
            "pubDate": 1790000000,
        }]})
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["salary_text"], "USD 50000 - 60000 per year")
        self.assertIn("only", jobs[0]["remote_scope"])
        screened = screen_job(jobs[0], self.settings)
        self.assertEqual(screened["eligibility"], "excluded")

    def test_himalayas_timezone_restrictions_must_include_india(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Junior Robotics Engineer", "companyName": "Acme", "companySlug": "acme",
            "guid": "junior-robotics-engineer-123", "applicationLink": "https://example.com/apply",
            "locationRestrictions": [], "timezoneRestrictions": [-5, 0, 1],
            "description": "Remote robotics engineer",
        }]})
        self.assertEqual(len(jobs), 1)
        self.assertIn("India not eligible", jobs[0]["remote_scope"])
        self.assertEqual(screen_job(jobs[0], self.settings)["eligibility"], "excluded")

    def test_himalayas_unrestricted_empty_location_and_timezone_lists_are_worldwide(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Junior Python Automation Engineer", "companyName": "Acme", "companySlug": "acme",
            "guid": "junior-python-automation-123", "applicationLink": "https://example.com/apply",
            "locationRestrictions": [], "timezoneRestrictions": [],
            "description": "Fully remote Python automation role",
        }]})
        self.assertEqual(len(jobs), 1)
        self.assertIn("Worldwide", jobs[0]["remote_scope"])

    def test_himalayas_skips_rows_without_required_current_api_identifiers(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Python Engineer", "companyName": "Acme", "slug": "old-slug",
            "applicationLink": "https://example.com/apply",
        }]})
        self.assertEqual(jobs, [])

    def test_himalayas_expired_listing_is_skipped(self):
        jobs = parse_himalayas({"jobs": [{
            "title": "Expired Python Engineer", "companyName": "Acme",
            "url": "https://himalayas.app/jobs/expired", "expiryDate": 946684800,
        }]})
        self.assertEqual(jobs, [])

    def test_jobicy_current_api_schema_and_listing_link(self):
        jobs = parse_jobicy({"jobs": [{
            "id": 42, "jobTitle": "Junior Robotics Engineer", "companyName": "Acme Robotics",
            "jobIndustry": ["Engineering"], "jobType": ["Full-time"], "jobGeo": "India",
            "jobLevel": "Entry-level", "jobExcerpt": "Python and ROS role",
            "jobDescription": "Python, ROS and robotics. Full-time, 1 year experience.",
            "url": "https://jobicy.com/jobs/42", "pubDate": "2026-12-20T00:00:00Z",
            "expiryDate": "2027-01-20T23:59:00Z", "salaryMin": 30000, "salaryMax": 40000,
            "salaryCurrency": "INR", "salaryPeriod": "monthly",
        }]})
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["apply_url"], "https://jobicy.com/jobs/42")
        self.assertEqual(jobs[0]["salary_text"], "INR 30000 - 40000 per month")
        screened = screen_job(jobs[0], self.settings)
        self.assertNotEqual(screened["eligibility"], "excluded")

    def test_jobicy_expired_listing_is_skipped(self):
        jobs = parse_jobicy({"jobs": [{
            "jobTitle": "Expired CAD Engineer", "companyName": "Acme",
            "url": "https://jobicy.com/jobs/expired", "expiryDate": "2000-01-01T00:00:00Z",
        }]})
        self.assertEqual(jobs, [])

    def test_greenhouse_remote_location_is_recognised(self):
        jobs = parse_greenhouse({"jobs": [{
            "title": "Junior Mechanical Design Engineer", "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            "location": {"name": "Remote - India"}, "content": "SolidWorks, CAD, full-time, 1 year experience.",
        }]}, "Acme")
        self.assertEqual(jobs[0]["remote_status"], "yes")

    def test_lever_hybrid_location_is_not_remote(self):
        jobs = parse_lever([{
            "text": "Mechanical Design Engineer", "hostedUrl": "https://jobs.lever.co/acme/1",
            "categories": {"location": "Hybrid - Chennai", "commitment": "Full-time"},
            "descriptionPlain": "CAD and SolidWorks role.",
        }], "Acme")
        self.assertEqual(jobs[0]["remote_status"], "no")

    def test_explicit_remote_phrase_can_be_in_description(self):
        self.assertEqual(infer_remote_status("Location not stated", "This is a fully remote position."), "yes")

    def test_wwr_rss_parser(self):
        xml = """<rss><channel><item><title>Acme: Remote CAD Engineer</title><link>https://weworkremotely.com/jobs/1</link><description>&lt;p&gt;SolidWorks&lt;/p&gt;</description><pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate><category>Design</category></item></channel></rss>"""
        jobs = parse_wwr(xml)
        self.assertEqual(len(jobs),1)
        self.assertEqual(jobs[0]["company"],"Acme")
        self.assertEqual(jobs[0]["remote_status"],"yes")


if __name__ == "__main__":
    unittest.main()
