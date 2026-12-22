from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class JobPilotV8FrontendTests(unittest.TestCase):
    def test_dashboard_loads_company_intel_module(self):
        html = (ROOT / 'site' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('<script src="company-intel.js"></script>', html)
        self.assertIn('data-action="company"', html)

    def test_company_research_dialog_and_export_are_present(self):
        html = (ROOT / 'site' / 'index.html').read_text(encoding='utf-8')
        for marker in ['companyDialog', 'ciRating', 'ciCount', 'ciConcerns', 'copyCompanyPrompt', 'exportCompanyAllBtn']:
            self.assertIn(marker, html)

    def test_company_research_included_in_private_backups(self):
        html = (ROOT / 'site' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('companyIntel:window.JobPilotCompanyIntel?.getAll()', html)
        self.assertIn('window.JobPilotCompanyIntel.importData(d.companyIntel)', html)
        self.assertIn('window.JobPilotCompanyIntel.importData(payload.companyIntel)', html)

    def test_ambitionbox_is_manual_link_out_not_scraped(self):
        js = (ROOT / 'site' / 'company-intel.js').read_text(encoding='utf-8')
        self.assertIn('site:ambitionbox.com/reviews', js)
        self.assertIn('site:ambitionbox.com/salaries', js)
        self.assertIn('site:ambitionbox.com/interviews', js)
        self.assertNotIn('fetch(', js)

if __name__ == '__main__':
    unittest.main()
