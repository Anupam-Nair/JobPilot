# Changelog

## v6.0.0 — Cloud-first rebuild

- Removed the desktop-first architecture, local Ollama dependency and authenticated browser automation from the default release.
- Rebuilt discovery around five public JSON/RSS feeds (Remote OK, Arbeitnow, Himalayas, Jobicy and We Work Remotely) and optional employer ATS APIs.
- Added explainable rule-based screening and explicit “Needs review” treatment for unverified remote scope, salary and role requirements.
- Added a mobile-friendly GitHub Pages dashboard with browser-local application stages and candidate notes.
- Added job-specific ChatGPT prompt handoff; CVs and private profile details are not sent to GitHub Actions.
- Added daily and manual GitHub Actions workflows, automatic commits of public feed snapshots, tests, attribution notes and deployment guide.
- No TinyFish dependency, no paid LLM API, no API keys required for the default feeds.
