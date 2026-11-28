# Her Guard

Her Guard is a safety-support prototype for checking harmful messages and suspicious links, organizing evidence, and reaching trusted support. It is designed as a demo: all checks are heuristic, contact alerts are simulated, and the support directory contains illustrative entries that must be verified before real-world use.

## Stack

- React + TypeScript + Vite frontend
- FastAPI backend for message and link checks
- Optional Supabase Auth/PostgreSQL integration point; guest mode remains available

## Run locally

1. Install Node.js 20+ and Python 3.11+.
2. In `frontend`, copy `.env.example` to `.env` if you want to change the API URL, then run `npm install` and `npm run dev`.
3. In `backend`, create and activate a virtual environment, run `pip install -r requirements.txt`, then `uvicorn app.main:app --reload --port 8000`.
4. Open the Vite URL. The frontend falls back to clearly labeled demo checks if the API is offline.

## Account access

The Account page supports Supabase email/password sign-in and sign-up. To enable it locally, copy `frontend/.env.example` to `frontend/.env`, add `VITE_SUPABASE_URL` and the project's public `VITE_SUPABASE_ANON_KEY`, then restart Vite. Configure email confirmation and allowed redirect URLs in Supabase. Without those values, use guest mode. Authentication is not wired to browser-stored demo records; they are not synced to an account.

## Events dashboard

The Events page contains fictional safety-awareness/fundraising events and sample attendance for guests. Guest-created events stay in local browser storage. When signed in and the backend is configured, event records load from Supabase through authenticated API routes with row-level security. Revenue is only a projection; there is no attendee registration, payment processing, or organization access control.

To connect account events, copy `backend/.env.example` to `backend/.env`, set `SUPABASE_URL` and `SUPABASE_ANON_KEY`, apply the migration in `supabase/migrations/`, and set the frontend's `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` to the same project. Restart both services after changing environment files.

Vercel deployment uses two projects linked to this repository: set the frontend project's Root Directory to `frontend` and the backend project's Root Directory to `backend`. Deploy the backend first, then set the frontend's `VITE_API_URL` to the backend deployment URL and deploy the frontend. On the backend, set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `FRONTEND_ORIGINS` to the frontend production URL. Keep all `.env` files out of Git.

## Prototype safety boundaries

- No automatic monitoring of messages or social accounts.
- Never paste real survivor information into this demo. Evidence stays in this browser's local storage and is not a secure evidence vault.
- No actual SMS, calls, emergency-service dispatch, or location sharing. Safe Exit only demonstrates a consent flow and simulated alert.
- Message and link results are not guarantees or professional advice. Link checks do not fetch/open submitted URLs.
- Support entries are placeholders; verify local services before relying on them.
- Do not deploy this prototype as a real safety service. Production requires security review, verified local resources, privacy/legal review, and tested operational integrations.

## Project layout

```text
frontend/  React application
backend/   FastAPI service
```

Deployment is intentionally not configured or performed.
