# JobPilot v8.0 feature matrix

| Capability | v8.0 status | Notes |
|---|---|---|
| Public job feed discovery | Included from v7.2 | Existing Python feeds and configured ATS boards retained |
| Local personalized job matching | Included from v7.2 | Browser-only candidate profile |
| Salary / degree / experience screening | Included from v7.2 | Evidence-based heuristics; uncertain facts remain for review |
| LinkedIn / Naukri / Indeed search | User-operated | Opens portal searches; no authenticated scraping |
| Manual vacancy capture | Included from v7.2 | User verifies and enters listing details |
| AmbitionBox review research | Search links + manual capture | No undocumented API or automated page scraping |
| AmbitionBox salary research | Search links + manual capture | User records role-relevant reported salary data |
| AmbitionBox interview research | Search links + manual capture | User records rounds/questions and source link |
| Glassdoor cross-check | Search link | User checks source manually |
| Official careers / company news checks | Search links | User confirms entity identity and vacancy |
| Review sample-size cautions | Included | JobPilot heuristic labels, not statistical confidence |
| Review recency warnings | Included | Based on latest review date entered by user |
| Company concern flags | Included | Descriptive cautions, not fraud conclusions |
| Private company research notes | Included | Browser localStorage by default |
| Company research export | Included | JSON export; unencrypted, store privately |
| ChatGPT research prompt | Included | User pastes into ChatGPT and verifies output |
| Backup / restore integration | Included | Adds company research to existing JSON/AES-GCM backup flows |
| One-click discovery trigger | Existing v7.2 optional Worker | Requires separately configured Cloudflare Worker and GitHub token secret |
| Persistent cloud browser | Not included | Separate browser execution service required |
| Automatic application submission | Not included | Human-controlled application process remains |

## Important distinction

A button that opens an AmbitionBox search is not an AmbitionBox API integration. JobPilot does not fetch, store, or republish review content. It stores the user's own notes and the rating/count they manually observed. The user must check current AmbitionBox terms and access rules before using any automated third-party integration.
