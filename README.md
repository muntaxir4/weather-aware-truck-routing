# Weather-Aware Truck Routing

Helps a truck driver pick the safest route. Enter an origin, destination, departure time and load weight. The app gets three truck routes, checks the forecast at each checkpoint **for the time the truck will be there**, rates the risk with fixed rules, and recommends a route. It explains every rating and ranking in plain English.

![Desktop: Denver to Salt Lake City with a 42,000 lb load. Three routes, checkpoints colored by risk, the corridor heatmap at +6 h, and the truck on the recommended Route C](docs/screenshots/desktop-heatmap.webp)

<p align="center">
  <img src="docs/screenshots/phone-map.webp" alt="Phone: full-screen map with the forecast slider and the recommendation in the peek strip" width="260">
  <img src="docs/screenshots/phone-results.webp" alt="Phone: ranked route cards; the fastest route ranks last because 54 mph wind with a 42,000 lb load is No Travel" width="260">
</p>

## What it does

- **Three truck routes** from TomTom's truck routing. The request includes the vehicle weight, so it can avoid roads with weight limits. When TomTom returns fewer than three, the app asks for more through a via-point offset to each side of the route and drops near-duplicates.
- **Checkpoints every 10, 25 or 50 miles**, each with an ETA, the weather at that ETA, a risk level and the reasons for it.
- **A recommendation** with a short reason on every route card: why it won, or what it lost on. Each card also names its worst hazard and where the truck meets it, e.g. "Snow 1.6 in/hr (High) at mile 50, Fri 21:34".
- **A map** showing all routes, checkpoints colored by risk (click one for details), and a summary for each route.
- **A corridor heatmap** covering the area around the routes, with a slider from 0 to 48 hours after departure. The slider track marks the selected route's time on the road, and a truck marker shows where the truck is at the slider's hour.
- **Warnings** when every route crosses No Travel conditions ("consider delaying departure"), when part of a route has no forecast yet, or when fewer than three distinct routes exist.

## How it works

```
form ─► POST /api/trips/plan/ ─► TomTom truck routes (+ via-point fallback)
                                 ─► checkpoints every N mi, ETA from TomTom's time-vs-distance guidance
                                 ─► one batched Open-Meteo request for all checkpoints
                                 ─► weather interpolated at each ETA ─► risk level + drivers
                                 ─► miles per level, average risk ─► ranking + reasons
     └─► POST /api/trips/corridor-forecast/ ─► grid around the routes ─► risk per point per hour 0–48
```

The routes appear first. The heatmap request goes out once the routes have arrived, so the cards and map never wait for it.

- **ETA:** TomTom's guidance gives `(routeOffsetInMeters, travelTimeInSeconds)` at each instruction. The app interpolates along that curve rather than assuming one average speed, so the ETAs follow traffic and road type.
- **Weather at the ETA:** a linear blend of the two forecast hours either side of the ETA. Rain is `rain + showers`; snow is `snowfall`, both in inches per hour. Open-Meteo stamps precipitation at the end of the hour it fell in, so the rate at each hour is the mean of the hours either side. Wind is the sustained `wind_speed_10m` in mph. If Open-Meteo has no values for later hours, the forecast ends there, and checkpoints after that are flagged instead of reusing the last value.
- **Miles per level:** each checkpoint covers half the gap to each neighbour, so the miles add up to the route length.

## Risk rules

| Condition    | Low   | Moderate   | High       | Severe    | No Travel |
| ------------ | ----- | ---------- | ---------- | --------- | --------- |
| Wind (mph)   | <25   | 25–<35     | 35–<45     | 45–<55    | ≥55       |
| Rain (in/hr) | <0.10 | 0.10–<0.25 | 0.25–<0.50 | 0.50–1.00 | >1.00     |
| Snow (in/hr) | <0.5  | 0.5–<1.0   | 1.0–<2.0   | 2.0–3.0   | >3.0      |

**Load rules** (they can raise a level, never lower it):

| Sustained wind | Load       | Result    |
| -------------- | ---------- | --------- |
| ≥55 mph        | any        | No Travel |
| 45–<55 mph     | >30,000 lb | No Travel |
| 35–<45 mph     | >40,000 lb | Severe    |

A checkpoint's level is the worst of wind, rain and snow, after the load rules. The thresholds are data tables in [`risk.py`](backend/routing/domain/risk.py), and every band edge has a table-driven test.

### Decisions where the brief left room

| Question                    | Decision                                                                                                                                                               | Why                                                                                                                                                                         |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Which side of a band edge?  | Each band includes its lower bound (35 mph is High). The No Travel lines follow the brief's wording exactly: wind ≥55, rain >1.00, snow >3.0.                          | One consistent rule, with the brief's own symbols where it gives them.                                                                                                      |
| Gusts                       | Shown at each checkpoint, but they don't change the level.                                                                                                             | The thresholds read as sustained wind. Counting gusts would rate most windy days a level higher.                                                                            |
| Truck weight sent to TomTom | Tare of 35,000 lb plus the load.                                                                                                                                       | The form asks for cargo; routing needs gross weight. 35,000 lb is a typical tractor-trailer tare.                                                                           |
| No Travel in the ranking    | Fewest No Travel miles comes before fewest Severe miles.                                                                                                               | The brief's list starts at Severe, but a No Travel mile is worse than a Severe one.                                                                                         |
| Departure window            | From 1 hour ago to 7 days ahead.                                                                                                                                       | Open-Meteo forecasts reach about 16 days, so this keeps every ETA plus the 48-hour slider inside the forecast.                                                              |
| Rounding before comparing   | Miles compared to 0.1 mi and average risk to 0.01.                                                                                                                     | Floating-point noise can't decide a ranking that a real difference further down should decide.                                                                              |
| Which alternatives count    | A route is dropped when it takes more than 1.5× the fastest route's time and is also more than 15 minutes slower, even if fewer than three remain (a warning says so). | The via-point fallback can otherwise offer a 20-mile detour for a 2-mile trip. The 15-minute floor keeps sensible options on short trips, where 1.5× is only a few minutes. |

## Recommendation

Routes are sorted by:

1. fewest No Travel miles
2. fewest Severe miles
3. fewest High miles
4. lowest average risk (the distance-weighted mean of Low 0 … No Travel 4)
5. shortest travel time

Each route gets reasons from the first criterion that separates it from the others. Examples: "12 fewer Severe miles than Routes B and C." "Same risk as Route A but 1 h 10 min slower."

## Heatmap

- **Grid:** points around all three routes, within 25–60 mi of a route. The spacing adapts so a long trip has about as many points as a short one: about 180, never more than 200. That's 6 mi apart on a short trip and about 60 mi on a cross-country one.
- **Data:** for each point the server computes a risk level for every hour 0–48, using the same rules as the checkpoints and the same load.
- **Upload once:** the frontend uploads one GeoJSON source with properties `r0 … r48`. Moving the slider only swaps paint expressions with `setPaintProperty`. There is no re-fetch and no `setData`, so dragging stays smooth.
- **Soft discs, not a density heatmap:** each point is drawn as a blurred disc in its exact risk color. A MapLibre `heatmap` layer adds up nearby weights, so a cluster of Moderate points would look Severe, and one No Travel point surrounded by Low would fade toward orange. A risk map should show the level the rules give, so each disc keeps its own color. The radius grows with latitude to offset the Web Mercator projection.
- **Checkpoints and routes** are also GPU layers (`circle`/`line`), not DOM markers.

## Performance and caching

| What         | Cache key                                                                 | TTL    |
| ------------ | ------------------------------------------------------------------------- | ------ |
| Place search | query text                                                                | 24 h   |
| Routes       | origin and destination rounded, departure hour, weight in thousands of lb | 1 h    |
| Forecast     | 0.05° grid cell and forecast start hour                                   | 30 min |

- **Cache backend:** Redis when `REDIS_URL` is set, otherwise in-memory.
- **Weather requests:** sent in batches of 100 locations, four at a time. Nearby points share a 0.05° grid cell, so they share a forecast.
- **Weather budget:** Open-Meteo's free tier counts each location as a call: 600 a minute, 5,000 an hour, 10,000 a day. One search needs a plan plus a corridor forecast, so a plan uses at most 380 checkpoints across its routes and the corridor at most 200. If the chosen interval needs more checkpoints (for example, 10-mi checkpoints on a cross-country trip), the plan moves to the next coarser interval (25, then 50 mi) and says so in a warning. If the limit is hit anyway, the API returns a 503 that says when to try again.
- **Payload size:** route lines are simplified before they're sent. Responses are gzipped.
- **Measured latency:** about 4–8 s for a cold 1,000-mile plan and 15–25 s for a cross-country one (most of it is TomTom computing alternatives with traffic), under 0.5 s when cached. A corridor forecast takes 1–2 s. TomTom routing calls may take up to 45 s before they time out, and the server allows 120 s per request.

## API

| Method | Path                            | Purpose                                 |
| ------ | ------------------------------- | --------------------------------------- |
| GET    | `/api/health/`                  | Liveness                                |
| GET    | `/api/geocode/?q=`              | Address autocomplete (US and Canada)    |
| POST   | `/api/trips/plan/`              | Routes, checkpoints, risk and ranking   |
| POST   | `/api/trips/corridor-forecast/` | Heatmap grid with levels for hours 0–48 |

Interactive docs are at `/api/docs/`, with the OpenAPI schema at `/api/schema/`. Errors always look like `{"error": {"code", "message"}}`. Upstream failures map to clear statuses: no route found → 422, provider unavailable or rate-limited → 502/503.

## Project layout

```
backend/routing/
  domain/      pure Python: risk rules, sampling, scoring, ranking, geometry. No Django, no I/O.
  providers/   TomTom and Open-Meteo adapters; they return domain types, never raw JSON
  services/    plan_trip.py and corridor_forecast.py wire providers to the domain
  api/         DRF serializers and thin views
  tests/       domain tests are table-driven; provider tests mock HTTP with respx, in the real APIs' response shapes
frontend/src/
  api/         fetch client, types, TanStack Query hooks
  store/       Zustand: selected route and checkpoint, forecast hour
  features/    trip-form, routes (cards), map (layers), forecast (heatmap, slider)
  theme/       MUI theme and risk palette
```

All business rules live in `backend/routing/domain/`. They have no Django or network dependencies, so they can be tested and read on their own.

## Run locally

Requires Python 3.13 with [uv](https://docs.astral.sh/uv/), and Node 24 with pnpm (`corepack enable pnpm`). You need a free [TomTom API key](https://developer.tomtom.com/). Open-Meteo and OpenFreeMap need no key.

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

### Docker

One image builds the frontend and serves it from Django (WhiteNoise) next to the API:

```bash
docker build -t truck-routing .
docker run -p 8080:8080 \
  -e TOMTOM_API_KEY=... -e DJANGO_SECRET_KEY=... -e ALLOWED_HOSTS=localhost \
  truck-routing
```

## Checks

```bash
cd backend && uv run ruff format --check . && uv run ruff check . && uv run pyright -p .. && uv run pytest
cd frontend && pnpm format:check && pnpm lint && pnpm test && pnpm build
```

CI runs the same checks on every pull request.

## Limitations

- **Average risk favors longer routes.** It is distance-weighted, as the brief implies, so the same hazard miles count for less on a longer route. When two routes tie on Severe and High miles, a longer detour can win on average risk even though the truck spends about as long in the bad weather. The app follows the brief's order exactly. A real product might compare total risk-miles instead, or let travel time decide when the averages are close.
- **ETAs are continuous driving time.** TomTom's travel time does not include the rest breaks that US hours-of-service rules require (11 hours of driving per shift), so on trips longer than a shift the truck reaches later checkpoints later than shown.
- **Forecast, not a guarantee.** Hourly model data at a 0.05° grid misses local effects such as mountain passes and lake-effect bands. Wind uses the 10 m forecast.
- **TomTom alternatives** sometimes differ only slightly. The via-point fallback finds a third distinct route when a reasonable one exists (see “Which alternatives count”), but it can't always.
- **Free weather tier.** A few cross-country searches in one minute, or about a dozen in one hour, can hit Open-Meteo's free limits (repeated searches come from the cache). A production deploy would use an Open-Meteo API key, whose paid plans have higher limits.
- **No accounts or saved trips.** There is nothing to store, so there's no database.
