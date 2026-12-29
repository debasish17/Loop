# Loop — Tasks Checklist

- [x] Write `PLAN.md`, `TASKS.md`, and `DECISIONS.md`
- [ ] Initialize Next.js (App Router, TypeScript strict, Tailwind) and install `@google/genai`, `prisma`, `@prisma/client`, `lucide-react`
- [ ] Configure `.env.example` and `.env`
- [ ] Create Prisma schema (`prisma/schema.prisma`) and run initial migration
- [ ] Write deterministic seed script (`prisma/seed.ts`) with 25 posts across 4 platforms over 30 days (2 viral, 3 flopped) + snapshots at 1m, 10m, 1h, 6h, 24h
- [ ] Implement `Connector` interface (`src/lib/connectors/types.ts`) and mock platform adapters (`src/lib/connectors/mock.ts`) with realistic views curve
- [ ] Implement Gemini AI service (`src/lib/ai/gemini.ts`) with strict JSON schema, 1 retry, number-grounding validation, and deterministic fallback (`src/lib/ai/fallback.ts`)
- [ ] Implement analytics & baseline helpers (`src/lib/analytics.ts`)
- [ ] Build API routes (`/api/ai/captions`, `/api/ai/coach`, `/api/posts`, `/api/posts/[id]`, `/api/publish`, `/api/pulse/[id]`, `/api/coach`)
- [ ] Build `MobileShell` (390px mobile-first, 1 bottom nav bar, "Simulated data" label)
- [ ] Build Screen 1: Caption Studio (`/studio`) with loading/empty/error states
- [ ] Build Screen 2: Publish Sheet (`/publish`) with checklist & live status transitions
- [ ] Build Screen 3: Live Pulse (`/pulse`) with 4s auto-refresh & baseline pace line
- [ ] Build Screen 4: Dashboard (`/dashboard`) with totals, trend chart, sortable table, and post detail (timeline + retention curve)
- [ ] Build Screen 5: Coach (`/coach`) with ranked evidence-backed suggestions & "Create the follow-up" handoff
- [ ] Run TypeScript check (`npx tsc --noEmit`) and production build (`npm run build`)
- [ ] Start dev server and verify A, B, C, D, E in browser
- [ ] Write `README.md` and `WALKTHROUGH.md`
