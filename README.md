# Relish (OOTD)

Wardrobe app: catalog what you own, auto-tag clothing photos, and get **what to wear today** recommendations from weather, occasion, and simple matching rules—not a black-box stylist.

Based on the [Wardrobe outfit recommendation system](bc-57d7b590-999b-4bdd-8acf-1f4156755300) plan.

## How it works

1. **Upload** a photo → optional `rembg` → **vision tagger** (mock / Ollama / Gemini) produces structured tags.
2. **Wardrobe** stores items; you can fix tags when the model is wrong.
3. **Outfit engine** — with `OUTFIT_PROVIDER=ollama`, Ollama **builds outfits from your wardrobe**, scores them, and orders the list (`hybrid` = rules generate candidates, AI re-ranks; `rules` = Python only, no AI).
4. **Feedback** (👍/👎) updates preferences over time.

## Stack

| Part | Now | Later |
|------|-----|-------|
| App | React + Vite PWA | React Native (Expo) |
| API | FastAPI | same |
| DB | Postgres (Docker) or SQLite | Supabase |
| Tagging | Mock / Ollama `qwen3-vl:4b` / Gemini | Marqo-FashionSigLIP |
| Weather | Open-Meteo | same |
| BG removal | `rembg` (optional) | same |

## Logs

With the API running from `backend/`, logs go to **`backend/logs/relish.log`** (rotating, ~5 MB × 5 files). Console and file share the same lines. Set `LOG_LEVEL=DEBUG` in `.env` for more detail. Each HTTP request gets a `request_id` in logs and response header `X-Request-Id`.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) **or** Python 3.11+ and Node 20+
- For real tagging: [Ollama](https://ollama.com/) with a vision model, or a Gemini API key

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000/docs  

Frontend (local dev):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 or https://localhost:5173 when `frontend/certs/` contains mkcert files.

### Phone on same Wi‑Fi (HTTPS + camera)

1. Create certs (replace IP with `ipconfig` IPv4):  
   `cd frontend/certs && mkcert localhost 127.0.0.1 192.168.1.15`
2. Install mkcert root on the phone (`mkcert -CAROOT` → `rootCA.pem`); on iOS enable **full trust** for that CA.
3. Run API on PC (PyCharm / uvicorn `:8000`).
4. `cd frontend && npm run dev` — Vite auto-enables HTTPS when `certs/localhost+2.pem` exists.
5. On the phone: `https://<your-PC-IPv4>:5173` (not `http`).

## Local dev without Docker

**Backend**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env
# Use sqlite in .env if you have no Postgres
uvicorn app.main:app --reload --port 8000
```

**Frontend** — same as above.

## Build order (from planning chat)

1. **Tagger** — photo in, tags out (test on ~20 pieces).
2. **Wardrobe** — upload, list, edit tags.
3. **Today's outfit** — weather + scoring rules.
4. **Feedback** — wear history and likes.
5. **Multi-user** — auth, hosting, privacy.

## Project layout

```
backend/     FastAPI, outfit engine, pluggable taggers
frontend/    React PWA UI
docker-compose.yml
```