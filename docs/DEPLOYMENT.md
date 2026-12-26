# Deployment Guide (Vercel + Render + Neon PostgreSQL)

## 1. Database — Neon PostgreSQL
1. Create a free project on [Neon](https://neon.tech).
2. Copy the PostgreSQL connection string (`postgresql://...?sslmode=require`).

## 2. Backend & Remote MCP Server — Render
1. Push `Twiggy-Genie/` to a public GitHub repository.
2. On [Render](https://render.com), click **New → Blueprint** (uses `render.yaml`) or **New → Web Service**.
3. Configure Build & Start Commands:
   - **Build**: `pip install -r requirements.txt && python scripts/import_dataset.py`
   - **Start**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/health`
4. Set Environment Variables:
   - `DATABASE_URL` = your Neon PostgreSQL connection string
   - `JWT_SECRET` = strong random hex string (`openssl rand -hex 32`)
   - `GEMINI_API_KEY` = your Google AI Studio Gemini key (optional)
   - `CORS_ORIGINS` = `https://<your-frontend>.vercel.app,http://localhost:5173`
   - `FRONTEND_URL` = `https://<your-frontend>.vercel.app`
   - `BACKEND_URL` = `https://<your-backend>.onrender.com`
   - `ORDER_SIMULATOR_ENABLED` = `true`
   - `ORDER_STAGE_INTERVAL_SECONDS` = `20`
5. Also install `psycopg2-binary` in `requirements.txt` (uncomment line) when connecting to PostgreSQL.
6. Verify live URLs:
   - `https://<your-backend>.onrender.com/health`
   - `https://<your-backend>.onrender.com/docs`
   - `https://<your-backend>.onrender.com/mcp/`

## 3. Frontend — Vercel
1. On [Vercel](https://vercel.com), import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `VITE_API_URL` = `https://<your-backend>.onrender.com`
4. Deploy! `frontend/vercel.json` handles SPA client-side routing automatically.

## 4. Docker Compose (Local Full Stack with PostgreSQL)
```bash
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend & MCP: `http://localhost:8000` (`http://localhost:8000/mcp/`)
- PostgreSQL: `localhost:5432`
