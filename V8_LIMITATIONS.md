# JobPilot v8.0 limitations and safe-use notes

This release upgrades a v6 repository directly and bundles the v7.2 matching/discovery foundations. It does not require installing the intermediate v7.2 package separately.

## AmbitionBox and employee-review data

JobPilot does not automatically extract AmbitionBox review pages. It opens targeted AmbitionBox searches and provides a private form to capture information the user checked. This avoids relying on an undocumented endpoint or assuming that public pages may be bulk-collected. The current public AmbitionBox FAQ describes user-submitted content, moderation and the simple-average calculation for overall ratings; it also notes that identity verification is not comprehensive in every case.

A rating is not a guarantee of conditions in a particular team, manager, location or role. Reviewers self-select; content may be old, sparse or contradictory. Always check review count, date, designation and location, and read both positive and negative reviews. A small number of ratings should be treated cautiously. JobPilot's sample labels are transparent heuristics only, not statistical confidence estimates.

## Job board access

LinkedIn, Naukri and Indeed remain external user-operated search portals in this release. No authenticated scraping, session-cookie reading, CAPTCHA bypass or automatic submissions are implemented. Vacancy discovery from their sites requires manual capture or an authorized partner/API integration.

## Company verification

Search links and saved notes do not prove a company's legitimacy. A similar company name, impersonation domain or stale review page can cause a false association. Verify the legal employer, official domain, recruiter email, original job post and employment location. No applicant should pay for a job, interview, registration or offer.

## Privacy

Company notes are stored in browser local storage by default. Anyone using the same browser profile on the same device may be able to access them. Exported JSON is unencrypted. Use the existing encrypted backup only after setting up the Cloudflare Worker and a strong passphrase; loss of that passphrase means the backup cannot be decrypted.

## AI limitations

The copied ChatGPT research prompt does not perform research by itself until pasted into ChatGPT with browsing available. Any AI-generated summary must be checked against the cited pages. Do not copy large passages of employee reviews into public output.

## Infrastructure limits

The company intelligence module is static client-side code and does not require a server or paid API. The one-click discovery trigger and encrypted cross-device backup still depend on the separately configured Cloudflare Worker. GitHub Actions schedules and third-party feeds may be delayed, unavailable or rate-limited.
