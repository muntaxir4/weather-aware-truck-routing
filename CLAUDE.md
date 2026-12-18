# Weather-Aware Truck Routing

A React + Django app that gives a truck driver 3 route options, samples the weather at the truck's estimated arrival time at checkpoints along each route, rates the risk with fixed rules, and recommends a route. Built as a time-boxed take-home assessment: at most 16 work hours.

**Grading:** 40% routes/weather/risk/recommendation logic · 40% UI, map and heatmap smoothness and performance · 15% code quality · 5% docs and Loom.
**The brief says: prioritize correctness and clarity over extra features.**

## Scope

- **Core:** 3 routes (via-point fallback when the API returns fewer); checkpoints every 10/25/50 mi with ETAs; risk + load rules; recommendation; map with routes, checkpoints, risk levels, ETAs and route summaries; heatmap along the corridor with a 0–48 h forecast slider; risk drivers and rank reasons shown in the UI; validation; loading and error states; tests; caching; hosted deploy.
- **Cheap, keep:** truck mode + vehicle weight in the routing request, address autocomplete, the "consider delaying" warning, a simple responsive layout.
- **Added on request (built):** floating, hideable glass panel on desktop; phone bottom sheet (MUI `SwipeableDrawer`); truck marker that follows the slider, with the trip's time on the road marked on the slider track.
- **Stretch (only after core is deployed):** slider play button, risk-colored route segments, Redis in production, automatic deploys.
- **Cut, do not build:** dark mode, Wind/Rain/Snow heatmap toggle, OpenAPI-to-TypeScript generation, any database or saved trips, any AI/LLM features.

Don't add anything outside this list without asking.

## Stack

- **Frontend:** React 19 + Vite + TypeScript (strict), **MUI** + MUI X Date/Time Picker, MapLibre GL via `react-map-gl/maplibre`, OpenFreeMap tiles, TanStack Query, Zustand, react-hook-form + zod, date-fns. Package manager: pnpm.
- **Backend:** Django 5.2 LTS + DRF + drf-spectacular, httpx, Django cache (Redis when `REDIS_URL` is set, otherwise LocMem). Tooling: uv, Ruff, pytest + pytest-django + respx.
- **External APIs:** TomTom Routing + Search (key: `TOMTOM_API_KEY`), Open-Meteo forecast (no key), OpenFreeMap (no key).
- **Deploy:** one Docker image (built frontend served by Django through WhiteNoise) on Google Cloud Run with `min-instances=1`.

## Layout

```
backend/
  config/settings/{base,dev,prod}.py
  routing/
    domain/      # pure Python: types, risk, sampling, scoring, recommendation, geo. No Django, no I/O.
    providers/   # TomTom + Open-Meteo adapters behind Protocols in base.py; they return domain types
    services/    # plan_trip.py, corridor_forecast.py: wire providers to domain logic
    api/         # DRF serializers, views, urls. Thin: validate → call service → serialize
    tests/
frontend/src/
  api/           # client, hand-written types.ts, TanStack Query hooks
  store/         # Zustand: selected route, forecast hour
  features/      # trip-form, routes, map (layers/), forecast
  theme/         # MUI theme, risk palette
  lib/           # formatting, risk colors
```

## Commands

uv lives in `~/.local/bin`; add it to `PATH` if a shell can't find it.

- Backend (`cd backend`): `uv run pytest` · `uv run ruff format . && uv run ruff check .` · `uv run pyright -p ..` (type check; config in the root `pyrightconfig.json`, which Pylance also reads) · `uv run python manage.py runserver` (dev settings; tests use `config.settings.test`)
- Frontend (`cd frontend`): `pnpm dev` (proxies `/api` to :8000) · `pnpm test` (Vitest) · `pnpm lint` (oxlint) · `pnpm format` (Prettier) · `pnpm build` (also type-checks)
- CI (`.github/workflows/ci.yml`) runs the same checks on every PR.
- The repo is on an NTFS (fuseblk) mount: `sed -i` fails there, so edit files with the editor tools. Installs are slow.

## Code rules

- `routing/domain/` never imports Django or makes network calls. All business rules live there and have unit tests.
- Every risk or recommendation rule has a table-driven test, including the exact band edges.
- Put units in names: `distance_mi`, `wind_mph`, `rain_in_hr`, `load_lb`, `duration_s`, `eta_utc`. Work in UTC internally and convert only for display.
- Keep thresholds in data tables in `risk.py`, not scattered `if` chains or magic numbers.
- Providers translate raw API responses into domain types right away. Raw JSON never leaves `providers/`.
- Views stay thin. Turn errors from outside APIs into clear 4xx/5xx JSON with a readable message.
- Frontend: use MUI theme spacing and palette tokens, not hard-coded pixels or colors. Draw checkpoints and the heatmap as MapLibre layers (`circle`/`heatmap`), never as DOM markers.
- Heatmap performance: load the GeoJSON once, with per-hour properties `r0…r48`. The slider only changes `heatmap-weight` via `setPaintProperty`, with no re-fetch or `setData`.
- Keep comments for the *why*. Write no speculative abstractions.

## Risk rules (decisions; also documented in README)

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph, sustained `wind_speed_10m`) | <25 | 25–<35 | 35–<45 | 45–<55 | ≥55 |
| Rain (in/hr = `rain + showers`) | <0.10 | 0.10–<0.25 | 0.25–<0.50 | 0.50–1.00 | >1.00 |
| Snow (in/hr, `snowfall`) | <0.5 | 0.5–<1.0 | 1.0–<2.0 | 2.0–3.0 | >3.0 |

- Each band includes its lower bound. The No Travel lines follow the brief exactly (wind ≥55, rain >1.00, snow >3.0).
- The checkpoint's level is the worst of the three conditions.
- **Load rules (raise the level, never lower it):** wind ≥55 → No Travel for any load; wind 45–54 and load >30,000 lb → No Travel; wind 35–44 and load >40,000 lb → Severe.
- Gusts are shown but don't count toward the level.
- Ordinal values: Low 0, Moderate 1, High 2, Severe 3, No Travel 4. Each result keeps `drivers`, a list of human-readable reasons.
- **Miles per level:** each checkpoint owns half the distance to each neighbour. **Avg risk:** distance-weighted mean of the ordinals.
- **Recommendation:** sort by `(no_travel_miles, severe_miles, high_miles, round(avg_risk, 2), duration_s)`. No Travel ranks before Severe (documented choice). Each route gets plain-English rank reasons.
- **Alternatives:** drop a route (TomTom's or via-point) that is both over 1.5× the fastest time and more than 15 min slower, even if fewer than 3 remain; warn when that happens. Check duplicates in TomTom's order (overlap is one-directional).
- **ETA:** interpolate along the route's time-vs-distance curve built from TomTom guidance (`routeOffsetInMeters`, `travelTimeInSeconds`). Weather at the ETA is interpolated linearly between the two hours either side. Open-Meteo precipitation is the total for the hour *ending* at its timestamp, so it is centred on the hour first.
- **Validation:** departure from now − 1 h to now + 7 days; load 0–80,000 lb; `vehicleWeight` = tare (35,000 lb default) + load.

## Git workflow

- **Repo:** private GitHub repo `muntaxir4/weather-aware-truck-routing`. It becomes public only when the user submits, never earlier.
- **One branch and one PR per build step,** branched from an up-to-date `main`. Branch names: `feat/…`, `fix/…`, `chore/…`, `docs/…`.
- **Commits:** small, conventional style (`feat(domain): …`, `fix(ui): …`). **No `Co-Authored-By` or other AI attribution lines** in commits or PR bodies.
- **Before each commit:** backend tests and Ruff pass, and the frontend lint, test and build pass, for whatever exists so far.
- **PR body:** *What* (the change), *Why* (the requirement it serves), *How tested* (commands run, manual checks).
- **Merging:** Claude merges with `gh pr merge --merge --delete-branch` once the checks pass, then pulls `main` before starting the next branch. Never force-push to `main`.

## Secrets

- Keep keys in `backend/.env`. It is gitignored. Only `.env.example` is committed.
- Never commit keys, and never send keys to the frontend. All external calls go through Django.
