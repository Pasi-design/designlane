# MVP validation — December 18, 2026

- npm test: 5 passing filter regression tests.
- Python unittest: 6 passing collector regression tests (adapter payloads, eligibility, safe URLs, stale/closed lifecycle, duplicate removal).
- Vite production build: successful.
- Real collection: 34/34 configured public API boards returned successfully; 81 active unique records after classification and deduplication.
- Chromium headless smoke tests: loaded real data, checked HTTPS direct application link, opened and closed details, switched to demo, selected Sri Lanka and remote (2 fictional eligible results), saved a role, checked saved view and persistence on reload, confirmed fictional applications are disabled, selected mobile filters, checked no horizontal page overflow at 320, 390, 768 and 1440 pixels. No browser JavaScript errors observed.
- Visually inspected desktop and mobile renders.
- Deployment workflow provided but not executed against a user-owned GitHub or Cloudflare account.
- Individual application forms, all country/region combinations, and employer reuse terms have not been independently tested; confirm original postings and permissions before public launch.
