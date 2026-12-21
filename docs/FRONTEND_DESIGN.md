# Stage 6 — Frontend design direction

## Product intent
An AI-assisted Anna University CGPA workspace for full-time B.E./B.Tech. Artificial Intelligence and Data Science students in affiliated non-autonomous colleges. The primary task is transcript image/PDF intake, OCR extraction, human correction, and only then a safe calculation when the academic policy gates are approved.

## Research references reviewed (20 Dec 2026)
These are design references and implementation inspiration, not assets to copy.

1. [Linear](https://linear.app/) — restrained product chrome, clear hierarchy, compact navigation.
2. [Stripe Dashboard](https://stripe.com/) — headline metric hierarchy, readable reporting and tables.
3. [Vercel Dashboard](https://vercel.com/) — status-first activity and deployment-style progress feedback.
4. [Notion](https://www.notion.so/) — approachable workspace navigation and content organization.
5. [Raycast](https://www.raycast.com/) — focused command/task interactions and compact controls.
6. [Airbnb](https://www.airbnb.com/) — clear task-oriented onboarding and approachable visual language.
7. [Framer](https://www.framer.com/) — polished typography, generous spacing and responsive marketing composition.
8. [Square UI](https://github.com/zerostaticthemes/square-ui) — open-source Next.js/Tailwind/shadcn dashboard layout patterns.
9. [Shadcn Dashboard](https://github.com/shadcndashboard/next-shadcn-dashboard) — responsive dashboard, forms, tables and chart patterns.
10. [Cloudflare frontend-design-saas skill](https://github.com/cloudflare/vibesdk/tree/main/skills/frontend-design-saas) — neutral-first SaaS surfaces, accessibility, data tables, empty states and app shells.

Additional implementation references:
- [Kiranism dashboard starter](https://github.com/jaspal-carleton/kiranism-dashboard)
- [Dashboard-Design](https://github.com/sjorsbogers/Dashboard-Design)
- [Shadcn UI](https://github.com/shadcn-ui/ui)

## Chosen visual system
- Brand: AURA / Anna University Result Intelligence.
- Canvas: warm near-white, deep ink/navy text, soft blue-violet and teal accents, one warm yellow CTA.
- Typography: system sans stack with strong display scale; no remote font dependency.
- Surfaces: white cards, subtle borders, restrained shadows, 16–24px radii.
- Navigation: desktop left rail; at tablet/mobile widths the rail is replaced by an accessible, horizontally scrollable section-navigation row below the top bar.
- Primary journey: Upload → Extract → Verify → Calculate → Report.
- AI affordances: explicit AI extraction labeling, processing feedback, confidence/review state; no claim that OCR is always correct.
- Upload: multiple semester files, accepted formats/limits, drag/drop and browse affordance.
- Review: editable course code, grade and semester; catalogue lookup is read-only provenance; user must tick each record as reviewed.
- Calculation: visibly locked while regulation and complete catalogue readiness flags are false.
- Accessibility: semantic landmarks, visible focus, labelled controls, live status regions, adequate contrast, reduced-motion support.

## Engineering constraints
- Keep the current FastAPI-served frontend/index.html; do not introduce a new JS framework or package install just for visual polish.
- Preserve existing API routes and payload contracts.
- Preserve upload limits, regulation resolution, human review, no server-side student-result persistence, and calculation fail-closed behavior.
- No fabricated CGPA values, no synthetic student data presented as real, and no automatic calculation before policy approval.
- Stage 6 implementation and automated Chromium browser verification are complete. Browser API responses are mocked for deterministic UI tests; Stage 7 continues full backend/API end-to-end release validation. Chromium mobile-device emulation covers 360×800, 390×844 and 768×1024 with touch enabled. Physical Android-device testing and production deployment are not claimed.

## Acceptance checklist
- [x] Desktop, tablet and narrow mobile layouts — Chromium desktop-context checks at 360, 390, 768 and 1365 CSS pixels, plus mobile-device emulation at 360×800, 390×844 and 768×1024; no physical handset claim.
- [x] Drag/drop and multi-file picker — browser tested with synthetic files and batch-limit checks.
- [x] Regulation resolver and catalogue lookup wiring — UI integration tested against deterministic API fixtures.
- [x] OCR status/errors and candidate rendering — synthetic extraction response tested in Chromium; live OCR accuracy is outside this UI test.
- [x] Editing a field invalidates the row's reviewed checkbox.
- [x] Export and print are enabled only when every row is reviewed.
- [x] Calculation lock remains explicit and unchanged.
- [x] Keyboard focus, live status semantics and reduced-motion handling.
- [x] HTML/JS syntax checks, seven Chromium tests (including three touch-enabled mobile-emulation cases) and 213 backend regression tests passed in CI (one non-blocking deprecation warning).
