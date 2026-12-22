# JobPilot v6 — Cloud-first remote job discovery and application workspace

JobPilot v6 is a **public-feed-first, cloud-run personal job-search tool**. It searches several public remote-job feeds and optional employer ATS boards, normalises listings, applies transparent screening rules, and publishes a responsive dashboard on GitHub Pages. ChatGPT is the reasoning and application-preparation layer: the dashboard copies a structured, job-specific prompt for use in ChatGPT.

It is intentionally **not** a fake TinyFish clone. It does not log in to LinkedIn/Naukri/Indeed, run a persistent browser, bypass access controls, or submit applications. Those are not reliably achievable with zero-cost GitHub-hosted compute and without site-specific permission.

## Included in this release

- **Five broad public sources:** Remote OK JSON, Arbeitnow JSON, Himalayas' public remote-jobs API, Jobicy public remote-jobs API, and We Work Remotely RSS.
- **Optional employer career boards:** Greenhouse, Lever and Ashby public posting APIs. Add the employer's board slug in `config/employers.json`.
- **Explainable screening:** remote status, India/work-location scope, job type, seniority/experience, disclosed INR salary, mandatory degree language, posting age, role keywords, and technical-skill matches.
- **Responsive dashboard:** search and filter by fit, company, role, location and pipeline stage; see evidence and unresolved checks; open the original listing / application link.
- **ChatGPT handoff:** generate a per-job application-analysis prompt or a shortlist prompt. ChatGPT drafts are reviewed by the candidate and are not sent automatically.
- **Private browser-local profile and tracker:** candidate notes and job stages live in this browser's local storage. They are not committed to the repository or sent to the discovery workflow. Export/import allows backup and moving the tracker to another device.
- **Scheduled automation:** daily search at 07:55 India Standard Time, plus manual GitHub Actions runs.
- **No API key, paid LLM, database, local installation, or TinyFish dependency required for the default setup.**

## Candidate preference defaults

The public screening rules are configured for: fully remote work; roles where work from India is permitted or at least checkable; full-time and paid internship/trainee roles; entry-level / junior / up to three years of experience; minimum disclosed compensation of ₹20,000 per month; and joining availability from 15 February 2027. Language-related work, translation, transcription, sales, business development, generic customer support, unpaid/volunteer and commission-only roles are excluded. Roles with a clear mandatory awarded bachelor's degree requirement are excluded.

The ₹20,000 floor is applied when an INR salary and pay period can be interpreted. Undisclosed salary is retained for review; non-INR pay is not converted using a stale hard-coded exchange rate. The 15 February 2027 joining date is included in the ChatGPT assessment prompt because public feeds rarely expose a reliable structured start date; it is not a fully automated start-date filter. Degree checks are phrase-based and cannot reliably infer a candidate's eligibility from every employer's wording.

## Architecture

```text
Public job feeds + public employer ATS APIs
                 |
                 v
     GitHub Actions (Python 3.12)
                 |
     normalize -> dedupe -> screen
                 |
                 v
     site/data/jobs.json + run.json
                 |
                 v
          GitHub Pages
                 |
       Dashboard in browser
           /           \
  local tracker       copy prompt
  local profile            |
                          v
                        ChatGPT
                          |
          role assessment / tailoring / drafts
                          |
                 Candidate reviews and applies
```

No ChatGPT API key is used. The dashboard does not automatically invoke ChatGPT: it copies a prompt and you paste it into the ChatGPT conversation where your CV is available. This keeps API spend at zero and prevents a public workflow from handling your CV.

## Setup: one-time GitHub deployment

You can do the setup from a browser on a phone or computer. No Python installation is required on your device.

1. Download and extract `JobPilot_v6_Cloud.zip`.
2. Create a **new public GitHub repository** named `jobpilot-v6` (public is required for GitHub Pages on GitHub Free). This means the source code, job feed and hosted dashboard are public; use this as a personal project, not a private or commercial SaaS service. Do not upload your CV, phone number, personal email, passwords, cookies, application answers, or private tracker exports.
3. Upload the contents of the extracted folder to the repository root. The `.github` directory must remain at the repository root, not inside another nested folder.
4. In the repository, open **Settings → Actions → General** and ensure workflow permissions allow the workflow to write repository contents (the workflow uses its built-in `GITHUB_TOKEN` only to update the public job-feed JSON). Then open **Settings → Pages**. Under **Build and deployment**, set the source to **GitHub Actions**.
5. Open **Actions**. Enable workflows if GitHub asks. Select **JobPilot v6 discovery** and press **Run workflow**.
6. Wait for that workflow run to finish successfully. It fetches public feeds, screens them, builds the site artifact and deploys the dashboard.
7. Open **Settings → Pages** and use the published URL. It normally follows `https://YOUR-USERNAME.github.io/jobpilot-v6/`.
8. The next searches run automatically each day at 07:55 IST. You can also start a manual run from **Actions → JobPilot v6 discovery → Run workflow**.

The starter `site/data/jobs.json` is intentionally empty. It is populated after the first successful GitHub Actions run. The GitHub Pages site and repository are public. The feed results are public job information. The dashboard's candidate profile and pipeline tracker are stored only in each browser's local storage; they are not written into the repository. If browser data is cleared or you change devices, use **Export tracker** first and then **Import tracker** on the other device. Store the export privately.

## Use it day to day

1. Open your GitHub Pages dashboard.
2. Use **Strong matches** first, then **Needs review**. A review label means at least one important fact was not clear in the feed; it does not mean the role is definitely suitable.
3. Open **Candidate profile** and enter your real education status, preferred roles and skills. These fields remain in the current browser only.
4. On each role, click **View source** and independently verify the opening, fully remote status, ability to work from India, compensation and pay period, experience, degree requirement and joining date.
5. Click **Prepare ChatGPT prompt**. Paste it into the ChatGPT conversation with your current CV. ChatGPT should return a GO / REVIEW / NO-GO decision, identify gaps, and draft truthful application material.
6. Review the draft, apply manually at the employer's application page, and update the pipeline stage to Applied / Interview / Rejected / Skipped.
7. Export the tracker periodically if you need a portable backup.

A shortlist prompt is also available at the top of the dashboard. `prompts/CHATGPT_OPERATOR.md` contains the full operator instructions for a ChatGPT conversation.

## Add more company career boards

Open `config/employers.json`. The three arrays support public board slugs:

```json
{
  "greenhouse": [
    {"company": "Example Company", "slug": "example-greenhouse-board-token"}
  ],
  "lever": [
    {"company": "Example Company", "slug": "example-lever-site-name"}
  ],
  "ashby": [
    {"company": "Example Company", "slug": "example-ashby-job-board-name"}
  ]
}
```

Use the actual board token/site name from that employer's public careers page. Do not guess slugs. These adapters retrieve published listings only; the employer-specific API may have rate limits or change its schema. After editing, commit the file and run **JobPilot v6 discovery** manually.

## Screening logic

- Listings explicitly marked onsite/hybrid are excluded. Listings without clear remote evidence are retained only as **Needs review**.
- India / worldwide / APAC scope must be visible to qualify as a strong match. Region-specific roles (for example, US-only) are excluded; unclear geography is flagged.
- A clear senior/leadership title or experience requirement above three years is excluded.
- Explicit language work, translation, transcription, sales, business development, general customer support, unpaid, volunteer and commission-only roles are excluded.
- Explicit INR compensation below ₹20,000/month (or the monthly equivalent when an annual INR figure is unambiguous) is excluded. Missing or unclear compensation is flagged, not treated as zero. Non-INR salaries are not converted automatically.
- Explicit mandatory awarded-degree language is excluded. Phrase matching can miss paraphrased requirements or flag context incorrectly; check the employer page.
- Scores are deterministic keyword scores, not machine-learning predictions. The dashboard shows the matching role/skill signals and flags.

## Data sources and attribution

- Remote OK public JSON API: `https://remoteok.com/api` — source credit and original listing link shown.
- Arbeitnow Job Board API: `https://www.arbeitnow.com/api/job-board-api` — refreshed by the provider; original listing link shown.
- Himalayas Remote Jobs API: `https://himalayas.app/jobs/api` — public jobs feed; every Apply action uses the feed's `applicationLink` unchanged, with visible Himalayas source credit. Expired listings are dropped. Empty country and timezone restriction arrays mean worldwide eligibility; a non-empty timezone restriction must include UTC+05:30 for India to qualify.
- Jobicy public Remote Jobs API: `https://jobicy.com/api/jobs?count=100` — no-key public feed with cursor pagination; the public API returns Jobicy listing URLs, which are preserved for the Apply action. Direct ATS links require Jobicy's paid API, so v6 does not request them. Visible Jobicy source credit is included.
- We Work Remotely RSS: `https://weworkremotely.com/remote-jobs.rss` — source credit shown; links return to the WWR listing.
- Optional Greenhouse Job Board API, Lever Postings API and Ashby Job Postings API — published employer board feeds only. The daily workflow writes only public job feed results and run metadata back to the public repository before deployment; it never writes the private browser profile, CV, or application tracker.

Remotive is not enabled in this release because its public API has a 24-hour delay and specific redistribution/attribution rules; add it only after checking the current terms for your intended display. No private portal scraping is used.

## Tests

The project uses only the Python standard library. Tests run automatically before publishing. To run them locally on any machine with Python 3.12:

```bash
python -m unittest discover -s tests -v
```

## Important limitations

1. **Not a TinyFish replacement:** no managed residential proxies, anti-bot access layer, hosted interactive Chromium session, or general-purpose web agent.
2. **No authenticated portal access:** LinkedIn, Naukri, Indeed and other account-only listings are not crawled. You may open them manually; JobPilot uses only public feeds and public ATS board APIs.
3. **No automatic applications:** it does not sign in, fill employer-specific forms, upload a CV, send a recruiter message, or click Submit. This avoids accidental submissions, account risk and unsupported form automation.
4. **Not exhaustive:** the feed coverage depends on each provider and the configured ATS boards. Some employers never publish remote roles through these feeds.
5. **Eligibility can be ambiguous:** “remote” may mean only a particular country. India eligibility, pay, job status and education requirements must be verified on the source page.
6. **No hosted LLM in GitHub Actions:** default v6 uses deterministic screening and ChatGPT prompt handoff. Qwen 2.5 via Ollama is not a persistent free cloud service on ordinary GitHub runners; downloading and running models for every action is slow, resource-limited and subject to GitHub runner quotas. Free hosted inference endpoints can change or impose rate limits, so no third-party inference dependency is assumed.
7. **Public repo / public website:** source code and public job listings are visible. Keep personal details and CVs out of GitHub. Browser-local profile and tracker do not sync automatically between devices.
8. **External services can change:** public feeds can rate-limit, go offline, change fields, or remove jobs. The dashboard reports source errors; it cannot guarantee feed completeness or job availability.
9. **Free does not mean unlimited:** GitHub Actions and Pages are subject to GitHub usage policies, limits and acceptable-use rules. Standard GitHub-hosted runners for public repositories are free under GitHub's documented policy. GitHub Pages is not intended to host a commercial online business or SaaS. External providers can also change terms or limits.

## Repository structure

```text
.github/workflows/discover.yml   # daily/manual discovery and Pages deploy
.github/workflows/tests.yml      # CI tests
config/settings.json             # screening rules and sources limits
config/employers.json             # optional employer ATS board slugs
jobpilot/discovery.py              # fetch, parse, dedupe, screen and publish
site/index.html                    # responsive dashboard + private local tracker
site/data/jobs.json                # generated public job data, committed by workflow
site/data/run.json                 # generated public run metadata
prompts/CHATGPT_OPERATOR.md        # ChatGPT workflow prompt
tests/test_discovery.py            # parser and screening tests
```

## Licence

MIT for the JobPilot code in this repository. Third-party job listings remain subject to their respective source terms and attribution requirements.
