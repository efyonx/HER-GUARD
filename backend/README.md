# FastAPI service

Copy `.env.example` to `.env`, set `SUPABASE_URL` and `SUPABASE_ANON_KEY`, then run with `pip install -r requirements.txt` and `uvicorn app.main:app --reload --port 8000`. Never put a Supabase service-role key in this app. The backend uses the signed-in user's bearer token so Supabase RLS remains in force.

Apply `supabase/migrations/202611280001_initial_schema.sql` to the Supabase project before using account-backed events. Configure `FRONTEND_ORIGINS` with the exact frontend origins.

- `GET /api/health` is a public process health check.
- `POST /api/check/message` and `POST /api/check/link` accept `{ "content": "..." }`. These endpoints use deliberately limited demo heuristics. They do not use OpenAI Moderation or Google Safe Browsing and must not be used to make safety decisions. Link requests are never fetched.
- `GET /api/me` validates a Supabase access token and returns the authenticated user's ID and email.
- `GET /api/events`, `POST /api/events`, and `DELETE /api/events/{id}` require a valid Supabase bearer token and use the user's database session with RLS.

Event attendance and payments are not implemented. Event records are private per user; only the owner can read, create, or delete their rows. No admin/service key is used.

For Vercel, use `backend` as the project Root Directory. `index.py` exports the FastAPI `app` for Vercel's Python runtime. Configure the environment variables in the Vercel project settings; do not upload `.env` files.
