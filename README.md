# JobPilot v8.0 — Company Intelligence Edition

JobPilot is a personal remote-job discovery dashboard with multi-source public-feed discovery, local candidate matching, private application tracking and company due-diligence research links. This v8 package upgrades the existing v6 GitHub project directly; there is no need to install v7.2 separately.

## Install

For the existing repository, download `JobPilot_v8_Upgrade_Pack.zip` and follow `V8_UPGRADE_GUIDE.md`. The upgrade deliberately omits `site/data/jobs.json` and `site/data/run.json` so your currently published job data is preserved.

## Main components

- `site/index.html`: dashboard UI
- `site/matcher.js`: browser-local job matching engine
- `site/company-intel.js`: company research links, private notes, sample-size cautions and export/import
- `jobpilot/`: public-feed discovery engine
- `.github/workflows/`: scheduled discovery, Pages deployment and automated tests
- `worker/`: optional secure workflow relay and encrypted backup

## AmbitionBox access boundary

AmbitionBox is integrated as targeted searches plus manual research capture. JobPilot does not claim an official review-data API or scrape review pages. User-entered ratings, counts and notes are kept privately in browser storage unless exported or encrypted-backup is enabled.

## Privacy

Candidate profile, match scores, manual job captures, applications and company assessments are stored in the local browser by default. Public job feeds, source code and dashboard are published through GitHub Pages. Never commit passwords, API tokens, CVs or private application records to the public repository.

See `V8_UPGRADE_GUIDE.md` and `V8_LIMITATIONS.md` before use.
