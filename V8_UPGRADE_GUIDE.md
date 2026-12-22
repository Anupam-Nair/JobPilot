# JobPilot v8.0 — Upgrade directly from your current v6 GitHub project

This package is designed for the existing v6 repository that already runs on GitHub Pages. It includes the v7.2 foundations plus the v8 company-intelligence feature. You do **not** need to install v7.2 separately.

The upgrade preserves the live public job-feed files `site/data/jobs.json` and `site/data/run.json`. Do not overwrite or delete them. The existing v6 browser profile/tracker storage keys are retained by the upgraded dashboard.

## What v8 adds

- Local personalized matching and transparent eligibility evidence from the v7.2 foundation.
- Existing public-feed discovery engine upgraded to the multi-source implementation (Remote OK, Arbeitnow, Himalayas, Jobicy, We Work Remotely and configured employer ATS boards).
- Company research panel on each job card.
- Targeted AmbitionBox searches for employee reviews, salary submissions, interview experiences and role-specific feedback.
- Cross-check searches for Glassdoor, official careers, company news and hiring warnings.
- Private manual company research capture: rating, review count, latest review date, category ratings, comparable-role salary notes, pros/cons themes, interview/role notes and source links.
- Evidence-aware sample-size and recency cautions. These are JobPilot heuristics, not official AmbitionBox confidence ratings.
- Copyable ChatGPT research prompt that tells the model not to invent review data or accusations.
- Company assessment export and inclusion in the existing private JSON/encrypted backup flows.
- Existing optional one-click search relay and backup worker from the v7.2 foundation.

## Before starting

1. Download `site/data/jobs.json` and `site/data/run.json` from your current GitHub repository as a backup.
2. Download and extract `JobPilot_v8_Upgrade_Pack.zip` on your Windows laptop.
3. Keep the existing GitHub repository and Pages settings. Do not create a new repository.
4. Do not upload this package as a ZIP to GitHub; upload/replace the files at their exact repository paths.

## Install order (GitHub website; no local software required)

### A. Upgrade the application engine and dashboard assets

1. In GitHub, open your existing repository and open the `site` folder.
2. Upload `company-intel.js` from the extracted package's `site` folder into this existing `site` folder. Its final path must be `site/company-intel.js`.
3. Upload `matcher.js` from the package's `site` folder into the same `site` folder, replacing the old copy if one exists.
4. Open the existing `site/index.html` in GitHub, click the pencil/Edit button, replace the entire file with the package's `site/index.html`, and commit. The v8 `index.html` is the dashboard file; you are replacing the old v6 dashboard, not creating a new nested folder.

### B. Upgrade the Python discovery engine and configuration

5. Open `config/settings.json` and replace its contents with the package version.
6. Open `config/employers.json` and replace its contents with the package version (this is a starter list for optional ATS board slugs).
7. Open `jobpilot/discovery.py` and replace its contents with the package version.
8. Open `jobpilot/__init__.py` and replace its contents with the package version.
9. Open `requirements.txt` and replace its contents with the package version.
10. Upload/replace `prompts/CHATGPT_OPERATOR.md` and add `prompts/SPECIALIST_AGENTS.md`.

### C. Add/replace tests

11. Open the existing `tests` folder. Upload/replace `test_discovery.py`, `test_matcher.cjs`, and `test_v7_frontend_assets.py` from the package.
12. Upload `test_company_intel.cjs` and `test_v8_frontend_assets.py` into the same `tests` folder.

### D. Update the two hidden workflow files using GitHub's editor

The `.github` folder already exists in your repository. Since Windows/GitHub's browser uploader may reject dot-prefixed folders, edit the existing files directly:

13. In GitHub, open `.github/workflows/discover.yml`, click Edit, replace its full contents with the package's `.github/workflows/discover.yml`, and commit. This keeps the daily 07:55 IST schedule, adds push-based redeployment and runs the v8 tests before publishing.
14. Open `.github/workflows/tests.yml`, click Edit, replace its full contents with the package's `.github/workflows/tests.yml`, and commit.

### E. Add the optional Cloudflare relay files

15. Create the `worker` folder if it does not already exist. Inside it, add `worker.js` and `wrangler.toml` from the package. These files are only needed for the dashboard's one-click search trigger and encrypted cloud backup.
16. If you already configured the v7.2 Cloudflare Worker, update its code using the package's `worker/worker.js`. Keep the GitHub token and trigger secret as server-side Worker secrets.
17. Do not put your GitHub token in GitHub Pages, `index.html`, `matcher.js`, public repository variables or a public file.

### F. Verify deployment

18. Open GitHub → Actions. Confirm the test workflow passes and the discovery workflow completes successfully.
19. Open the Pages dashboard and hard-refresh it (`Ctrl+F5` on Windows).
20. Open a vacancy card and click **Company intelligence**. You should see AmbitionBox review, salary, interview and role-specific search links plus the private assessment form.
21. Check that your existing jobs are still displayed. The workflow will refresh `jobs.json` and `run.json` itself; they were intentionally omitted from the upgrade package to avoid overwriting your live data.

## Optional one-click search setup

The dashboard's one-click search uses the Cloudflare Worker relay from v7.2. If you have already deployed it, keep the Worker URL and shared key in the dashboard's Cloud controls. If not, deploy `worker/worker.js` in Cloudflare Workers and configure these variables: `GITHUB_OWNER`, `GITHUB_REPO`, `WORKFLOW_FILE=discover.yml`, `DEFAULT_BRANCH=main`, and `ALLOWED_ORIGIN` equal to the website's origin (scheme + host only, no path). Configure `GITHUB_TOKEN` as a Worker secret using a fine-grained GitHub token with Actions read/write on this repository; configure `TRIGGER_SECRET` as another Worker secret. Then enter the Worker URL and trigger secret in JobPilot → Cloud controls. Never put the GitHub token in the dashboard.

## AmbitionBox company research workflow

1. Open a job card's **Company intelligence** panel.
2. Open AmbitionBox employee reviews and verify that the company identity matches the legal employer in the vacancy.
3. Record the displayed overall rating, review count and latest review date observed.
4. Read both positive and negative reviews; prioritize recent reviews from the relevant role, function and location.
5. Open salary and interview searches for the closest designation and experience level.
6. Cross-check Glassdoor, the official careers page, public company information and credible recent news.
7. Record concise themes and source URLs; do not copy large portions of review text.
8. Save the assessment. It stays in this browser. Use Export or the existing encrypted backup to move it to another device.
9. Click **Copy AI research prompt** and paste it into ChatGPT if you want a structured second-pass assessment.

## AmbitionBox data and interpretation

AmbitionBox's FAQ says its overall company rating is the simple average of published overall review ratings. The FAQ also describes moderation and notes that reviewer identity verification is not comprehensive in every case. JobPilot therefore records rating and count separately, labels sample size, and avoids treating ratings as facts about every team or a fraud determination. Read AmbitionBox's current FAQ and Community Guidelines before relying on review content.

## Rollback

If the dashboard does not load, use GitHub commit history to restore the previous `site/index.html`. If Actions fail, restore the previous workflow file(s) from commit history. The public job-feed JSON files are not overwritten by this package; if needed, restore the backups you downloaded before starting.
