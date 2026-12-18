# Designlane — UI/UX Job Finder

A free-tier static job board for UI, UX and product design jobs. It combines public job board APIs, conservative geographic matching, saved jobs and direct employer application links. No paid API, AI model, database, server, login, or account credentials are required to run locally.

## Included snapshot

Collected December 18, 2026 (11:41 AM Sri Lanka time): **81 unique active source-confirmed listings**, 23 hiring companies, 34/34 boards reached. Greenhouse: 55; Ashby: 17; Lever: 9. Work types: 25 remote, 15 hybrid, 3 onsite and 38 not specified. The separate demo has 9 fictional examples. These counts describe only the bundled snapshot and will change.

## Quick start (Windows, macOS or Linux)
1. Install Node.js 22 LTS and Python 3.12+, then extract the ZIP.
2. Open the `design-job-finder` folder in VS Code or a terminal (the folder containing package.json).
3. Run:

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite (usually http://localhost:5173). Live mode displays the included collection snapshot, not a real-time search. Demo mode uses a separate fictional file with disabled apply links. Saved listings are browser-local.

## Refresh live jobs
In a second terminal in the same folder:

```sh
python -m collector.main
```

On Windows use `py -3.12 -m collector.main` if Python is not on PATH. No pip install is necessary. Reload the browser or click Source status → Reload snapshot. The collector needs outbound HTTPS access to public ATS APIs. Errors (including 404 boards) are shown in Source status; they do not count as successful checks. An exit code of 2 means all configured boards failed. You can edit config/companies.json to remove unavailable sources or add verified companies.

## Architecture

```
Public employer boards (Greenhouse / Lever / Ashby)
      -> Python fetch + classification + deduplication
      -> public/data/jobs.json (atomic write)
      -> React / Vite / Tailwind static frontend
      -> Cloudflare Pages
```

- `collector/adapters.py`: read-only public API clients, bounded concurrency, timeouts, simple retries, Lever pagination.
- `collector/classifier.py`: role keywords, explicit workplace rules, conservative geographic inference, skills, seniority, HTTPS validation.
- `collector/main.py`: snapshot lifecycle and source reports.
- `config/companies.json`: editable starter board registry; candidate identifiers may move or fail.
- `public/data/jobs.json`: real public-board snapshot, including stale/closed statuses and duplicate markers when applicable.
- `public/data/demo.json`: explicitly fictional samples. No application links.
- `src/`: UI, filtering logic, styles, countries and indicative region definitions.
- `tests/`: collector and frontend filter regression tests.
- `.github/workflows/`: test/build and scheduled collection.
- `wrangler.toml`, `public/_headers`, `public/_redirects`: Cloudflare Pages config.
- `AGENTS.md`: project rules for future developers and AI coding agents.

## Deploy using GitHub + Cloudflare Pages (free tier)

1. Create a GitHub repository, preferably public if you want standard GitHub-hosted Actions minutes to be free. Don't upload `node_modules`, `dist`, or secrets. Review the source permissions before public distribution.
2. From the extracted project folder:

```sh
git init
git add .
git commit -m "Initial Designlane MVP"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

3. In GitHub, go to the repository **Settings → Actions → General** and ensure workflows are enabled and permitted to write repository contents (organization and branch protection policies may restrict this). The workflow uses `contents: write`; the default branch must allow its bot commits. Do not bypass protection on a production repo; configure an approved update process if direct writes are disallowed.
4. Open **Actions → Refresh design job listings → Run workflow**. Verify the log and the updated `public/data/jobs.json` commit. Scheduled jobs run only on the default branch. GitHub can delay schedules or disable them in inactive public repositories.
5. In Cloudflare dashboard open **Workers & Pages → Create application → Pages → Import an existing Git repository**. Connect GitHub and select the repo.
6. Set production branch `main`, framework React (Vite), build command `npm run build`, output directory `dist`, root directory blank (repo root). Set environment variable `NODE_VERSION=22` if necessary; .node-version is provided.
7. Save and deploy. Your site receives a free `*.pages.dev` URL. Test the data strip, source status and direct application links.
8. Subsequent bot commits normally trigger the linked Pages builds. Confirm the first automated update appears on the Pages deployments screen; if integration settings prevent a rebuild, use a manual deployment or an approved Cloudflare deploy hook stored as a GitHub secret (never in source). No paid plan or token is needed for the normal Git integration.
9. Optional: use the Pages project's **Custom domains** to connect a subdomain you already own. A custom domain is not included in the free infrastructure target.

Scheduled collection: four runs per day (00:00, 06:00, 12:00, 18:00 Sri Lanka time), approximately 120–124 builds/month if each push deploys. Free-tier limits and terms can change; verify your account's allowances. Private repos consume their included Actions minutes. No uptime guarantee.

## Add sources
A registry entry is a source name, employer display name and public board identifier:
```json
{"company":"Example","source":"greenhouse","board":"example"}
```
For EU Lever use `"region":"eu"`. Verify that the board is actually the company's official recruitment board and that public indexing/reuse is permitted. Public access to an API is not blanket permission to republish job content. Add only permitted sources; remove boards on request. The app stores limited metadata and derived tags, not copied descriptions. Never collect private applications, personal profiles or restricted material. No LinkedIn/Indeed scraping or circumvention.

Official docs:
- https://developers.greenhouse.io/job-board.html
- https://github.com/lever/postings-api
- https://developers.ashbyhq.com/docs/public-job-posting-api
- https://developers.cloudflare.com/pages/configuration/build-configuration/
- https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule

## Data quality & constraints
- Verified = published on a successfully retrieved source board at verifiedAt. It is **not** independent confirmation from the employer or an application form availability test.
- Jobs omitted from a successful board check become stale after one miss and closed after two; source failures mark stale without increasing misses. Closed records are retained for 60 days after last verification. A saved listing can disappear after that retention period or provider changes.
- Deduplication uses stable source IDs plus canonical HTTPS application URLs with tracking parameters stripped. Distinct URLs may represent the same job; separate geographic postings intentionally remain distinct.
- Missing arrangement, experience and posting dates are shown as not specified; do not assume onsite or mid-level. Newest uses posting date where supplied, otherwise first-discovered date. Greenhouse/Lever dates may not be published.
- Remote eligibility uses explicit country/region language and metadata. Region coverage is indicative, not exhaustive; timezone, visas and employer-specific restrictions may differ. Unknown remote eligibility is excluded from country-filter results unless enabled. Confirm the original posting.
- A city text filter matches the source's location text, not coordinates. Some cities/countries are ambiguous or unrecognized. No geolocation API or paid enrichment is used.
- Keyword classification can miss roles or include adjacent roles. Improve rules and source-specific handling as needed.
- This is an initial monitored registry, not a comprehensive worldwide index. There is no user account, email alerting, salary normalization, or job application submission.
- All browser saved jobs use localStorage; clearing browser storage removes saves.

## Tests and production build
```sh
npm test
python -m unittest discover -s tests -p 'test_*.py'
npm run build
npm run preview
```
The output is `dist/`. The test workflows run independent of collection. Test deployment with your GitHub and Cloudflare account; neither account is connected by this source delivery.
