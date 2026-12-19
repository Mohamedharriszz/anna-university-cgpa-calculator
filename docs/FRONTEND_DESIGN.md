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
- Navigation: desktop left rail, mobile compact top bar and horizontally scrollable workflow.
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
- Stage 6 is frontend implementation; Stage 7 will validate full end-to-end behavior. No production deployment in this stage.

## Acceptance checklist
- [ ] Desktop and narrow Android viewport layouts.
- [ ] Drag/drop and multi-file picker.
- [ ] Existing regulation resolver and catalogue lookup wiring.
- [ ] OCR status/errors and candidate rendering.
- [ ] Edit invalidates the row's reviewed checkbox.
- [ ] Export/print enabled only when every row is reviewed.
- [ ] Calculation lock remains explicit.
- [ ] Keyboard focus, live status and reduced-motion handling.
- [ ] HTML/JS syntax checks and backend regression suite.
