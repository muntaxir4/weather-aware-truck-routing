# Weather-Aware Truck Routing

Helps a truck driver pick the safest route. For a given origin, destination, departure time and load weight, the app compares three routes using the forecast weather at the truck's estimated arrival time at each checkpoint, together with travel time.

> Work in progress. The full write-up (architecture, risk-rule decisions, screenshots) comes with the final docs.

## Stack

- **Frontend:** React 19, Vite, TypeScript, MUI, MapLibre GL (OpenFreeMap tiles), TanStack Query, Zustand
- **Backend:** Django 5.2, Django REST Framework, drf-spectacular
- **External APIs:** TomTom (truck routing and geocoding), Open-Meteo (hourly forecast)

## Run locally

Requires Python 3.13 with [uv](https://docs.astral.sh/uv/), and Node 24 with pnpm (`corepack enable pnpm`).

```bash
# Backend: http://127.0.0.1:8000
cd backend
cp .env.example .env          # then set TOMTOM_API_KEY
uv sync
uv run python manage.py runserver

# Frontend: http://localhost:5173 (proxies /api to the backend)
cd frontend
pnpm install
pnpm dev
```

API docs: http://127.0.0.1:8000/api/docs/

## Checks

```bash
cd backend && uv run ruff format --check . && uv run ruff check . && uv run pytest
cd frontend && pnpm format:check && pnpm lint && pnpm test && pnpm build
```
