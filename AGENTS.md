# Designlane project instructions

## Architecture
- React 19 + Vite + Tailwind CSS responsive static app. No backend requests from the browser except local JSON. Use Lucide icons and the existing understated forest-green design system.
- Python collectors in collector/; public Greenhouse, Lever, Ashby and SmartRecruiters posting endpoints, plus explicitly configured public employer HTML/JSON-LD pages using free lxml. Do not add arbitrary website crawling; check robots/noindex and provider terms. Company registry in config/companies.json.
- public/data/jobs.json is generated live snapshot. public/data/demo.json contains fictional listings, clearly labeled with no application links. Never mix them.
- GitHub Actions refreshes every 6 hours; Cloudflare Pages builds dist from the default branch.

## Engineering rules
- Run npm test, python -m pip install -r requirements.txt, python -m unittest discover -s tests -p 'test_*.py', npm run build after changes. Add regression tests to the relevant suite.
- Preserve IDs, firstSeen, and source verification timestamps. A fetch failure marks stale, not closed. Two successful absent-board checks close a posting. Do not fabricate publish dates, salary, scope, work type or experience.
- Never label unknown remote eligibility worldwide. Location/region matching is informational, not a guarantee of legal eligibility. Keep explicit restrictions visible.
- Add only public permitted endpoints; check provider and employer terms before distributing data publicly. Respect rate limits, retry modestly, no credential bypass, no LinkedIn/Indeed scraping. Store minimum metadata, links and derived skill tags, not descriptions.
- Keep demo applications disabled. Validate HTTPS links, open in new tab safely, do not render third-party HTML.
- Keep accessible labels, keyboard focus, contrast, native dialogs, and responsive widths 390/768/1440. Do not add unnecessary marketing sections or paid APIs.
- All saved jobs stay local; no personal data collection without an explicit future design decision.
- Keep package-lock.json and README deployment instructions synchronized. Never commit secrets, node_modules or build output.

- Preserve Sri Lanka quick filters and distinguish explicit local locations, unknown local employer locations and remote eligibility. Keep link-only discovery sources outside collection and counts.
