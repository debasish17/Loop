# Loop — Decisions Log

- **Database**: Chose SQLite via Prisma (`prisma/dev.db`) because no Postgres/Supabase credentials are present in the workspace; schema is standard relational and portable to Postgres.
- **UI Framework**: Chose Next.js 15 App Router with Tailwind CSS and `lucide-react` icons, avoiding heavy UI component libraries to keep bundle small and TypeScript strict.
- **Mobile-first Shell**: Framed the app in a 390px-wide mobile container centered on desktop with a single bottom navigation bar across all 5 screens.
- **AI Fallback**: Implemented a deterministic template generator in `src/lib/ai/fallback.ts` when `GEMINI_API_KEY` is absent, and enforced strict JSON parsing + 1 retry + number-grounding check on all Gemini responses.
- **Live Pulse Refresh**: Set polling interval to 4 seconds so Live Pulse updates at least 5 times in 60 seconds without overwhelming the local server.
- **State Handoff**: Used `sessionStorage` + URL query params to pass video/caption/brief state cleanly between Coach -> Caption Studio -> Publish Sheet -> Live Pulse.
- **Runtime Pivot**: Node.js/npm/npx is not installed on this machine; pivoted to Python 3.9.6 (`ThreadingHTTPServer` + `sqlite3` + `urllib.request`) with a zero-build mobile-first 390px web UI so the app runs immediately and reliably.
