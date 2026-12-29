# Loop — Architecture & Implementation Plan

## 1. Stack Choice
- **Framework**: Next.js 15 (App Router, TypeScript strict, `no any`)
- **Styling**: Tailwind CSS (mobile-first 390px viewport container with responsive desktop framing, clean dark/light or crisp studio aesthetic)
- **Database**: SQLite via Prisma ORM (`prisma/dev.db`) for zero-config local persistence that survives refreshes, with schema easily portable to Postgres/Supabase.
- **AI**: Google Gen AI SDK (`@google/genai`) called exclusively from server-side Route Handlers (`/api/ai/*`). Strict JSON schema validation + 1 retry on malformed output + deterministic template fallback when `GEMINI_API_KEY` is missing.
- **Icons**: `lucide-react`

## 2. File Tree
```
Loop/
├── .env.example
├── .env
├── PLAN.md
├── TASKS.md
├── DECISIONS.md
├── README.md
├── WALKTHROUGH.md
├── prisma/
│   ├── schema.prisma
│   └── seed.ts
├── src/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                 # Redirects or renders Caption Studio / Dashboard
│   │   ├── studio/page.tsx          # Screen 1: Caption Studio
│   │   ├── publish/page.tsx         # Screen 2: Publish Sheet
│   │   ├── pulse/page.tsx           # Screen 3: Live Pulse
│   │   ├── dashboard/page.tsx       # Screen 4: Dashboard & Post Detail
│   │   ├── coach/page.tsx           # Screen 5: Coach
│   │   └── api/
│   │       ├── ai/captions/route.ts
│   │       ├── ai/coach/route.ts
│   │       ├── posts/route.ts
│   │       ├── posts/[id]/route.ts
│   │       ├── publish/route.ts
│   │       ├── pulse/[id]/route.ts
│   │       └── coach/route.ts
│   ├── components/
│   │   ├── MobileShell.tsx          # 390px mobile-first shell + bottom nav + "Simulated data" badge
│   │   └── ...screen components
│   └── lib/
│       ├── prisma.ts                # Prisma singleton
│       ├── connectors/
│       │   ├── types.ts             # Connector interface (connect, upload, publish, fetchMetrics)
│       │   └── mock.ts              # Mock implementations for IG, YT, TT, LI + views curve
│       ├── ai/
│       │   ├── gemini.ts            # @google/genai wrapper, JSON schema, retry, number-grounding guard
│       │   └── fallback.ts          # Deterministic template fallback
│       └── analytics.ts             # Baseline medians, engagement rate, watch-through, sample-size checks
```

## 3. Data Model (Prisma / SQLite)
- `Workspace`: `id`, `name`, `createdAt`
- `User`: `id`, `workspaceId`, `email`, `name`
- `SocialAccount`: `id`, `workspaceId`, `platform` (`instagram` | `youtube` | `tiktok` | `linkedin`), `handle`, `connected`
- `Post`: `id`, `workspaceId`, `title`, `videoUrl`, `durationSec`, `aspectRatio`, `hookScore`, `publishedAt`, `status`
- `PostVariant`: `id`, `postId`, `platform`, `caption`, `hashtags`, `status` (`queued` | `uploading` | `processing` | `published` | `needs_action`), `statusReason`, `platformPostId`
- `PublishJob`: `id`, `postId`, `scheduledFor`, `status`, `createdAt`
- `MetricSnapshot`: `id`, `postVariantId`, `capturedAt`, `minutesSincePublish`, `views`, `likes`, `comments`, `saves`, `shares`, `watchTimeSec`, `followersGained`
- `Transcript`: `id`, `postId`, `rawText`, `linesJson`
- `CaptionVariant`: `id`, `postId`, `platform`, `hook`, `body`, `cta`, `hashtagsJson`, `sourceLine`
- `Insight`: `id`, `postId`, `signal`, `value`, `baselineValue`, `direction`, `evidence`
- `Recommendation`: `id`, `postId`, `text`, `evidence`, `impact`, `status`, `followUpBrief`

Seed: 25 posts across 4 platforms over 30 days (2 viral, 3 flopped, 20 normal) with snapshots at 1m, 10m, 1h, 6h, 24h.

## 4. Five Screens & States
All screens share the 390px mobile-first shell, single bottom navigation bar (Studio, Publish, Pulse, Dashboard, Coach), and a clear "Simulated data" indicator.
1. **Caption Studio (`/studio`)**: Upload video (mock file picker / drag-drop) or paste transcript, select target platforms, generate 3 caption variants (hook, 1-3 line body, CTA, 3-6 hashtags, adapted to platform limit, showing source transcript line). States: empty, loading (generating), populated, error.
2. **Publish Sheet (`/publish`)**: One upload/video summary, pick platforms, edit caption per platform, per-platform checklist (aspect, duration, privacy), Publish now or Schedule, live status row per platform (`queued -> uploading -> processing -> published | needs action` with plain-word reason). States: empty, ready, publishing, completed, error.
3. **Live Pulse (`/pulse`)**: Select/view post in first 24h; views, watch time, likes, comments, saves, shares, follows per platform; auto-refreshes every 4 seconds; pace line against account's own baseline ("your median at 1 h is X views"). States: empty (no recent post), loading, live-updating, error.
4. **Dashboard (`/dashboard`)**: Totals (sum of all post rows), trend chart, sortable post table (views, engagement rate, watch-through), and post detail drawer/view with metric timeline and retention curve. States: loading, empty, populated, error.
5. **Coach (`/coach`)**: 1-3 ranked suggestions per post, each citing the exact number from the creator's data and stating one concrete change; "Create the follow-up" button that opens Caption Studio pre-filled with a brief. Enforces `< 8 comparable posts` sample-size guard. States: loading, empty, populated, error.
