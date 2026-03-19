# Local Startup Commands (Order Matters)

## Prerequisites
- Install Docker Desktop and ensure the Docker daemon is running.
- Install `pnpm` (Node.js) for local builds (optional; Docker builds dependencies in containers).

## 1) Create environment file

PowerShell:
```powershell
Copy-Item .env.example .env
```

## 2) Start the full stack (web + api + worker + postgres + redis)

```powershell
docker compose up --build
```

## 3) Wait until the UI is ready
- Open `http://localhost:3000` in your browser.
- The API seeds demo analyses on an empty DB (default).
- If you don’t see results immediately, refresh after a short moment (worker finishes the queued demo analyses).

