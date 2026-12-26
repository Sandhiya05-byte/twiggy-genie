# Twiggy Genie

Twiggy Genie is a food-ordering assistant built around the official India AI Open Round 2 dataset. It imports the supplied 120 restaurants, 3,000 dishes and 40 sample intents; applies diet, allergen, budget and confirmation checks in the backend; and exposes the same commerce operations as REST endpoints and authenticated MCP tools.

**Important:** nothing is deployed by this repository setup. The deployment files are preparation only; no public app or API URL has been created or verified.

## What is included

- React + Vite + Tailwind responsive shopping/chat UI.
- FastAPI + SQLAlchemy backend; SQLite locally and PostgreSQL through `DATABASE_URL` in production.
- Registration, login, Argon2 password hashing, signed JWTs, user profiles and per-user carts/orders.
- Official restaurant/dish data in `data/source/twiggy_genie_v1/`. Startup imports the real JSON records; it fails rather than substituting made-up data.
- Eight typed MCP tools over the official MCP SDK's Streamable HTTP transport at `/mcp`, protected by the same JWT bearer token.
- Gemini `generateContent` function calling when `GEMINI_API_KEY` is configured. Without a key, a local deterministic planner keeps the app usable; that fallback is not a generative model.
- Short-lived, one-use order confirmation IDs, explicit confirmation before checkout, user/cart binding and a background status simulator.

## Requirements

- Python 3.12 (the project was tested with Python 3.12.6).
- Node.js 20 or newer and npm.
- A Gemini API key only if you want model-backed natural-language function calling. The app does not require the key for REST, MCP, or local fallback use.

## Run locally (Windows PowerShell)

From the project directory:

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
npm ci
```

Edit `.env` and set a long, random `JWT_SECRET`. Optionally set `GEMINI_API_KEY`. Keep `.env` private; it is ignored by Git.

Start the API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

Start the frontend in another terminal:

```powershell
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). The backend creates its local SQLite database and imports the official dataset on first startup. API docs are at `http://localhost:8000/docs`; health is at `/health`.

The default `DATABASE_URL` is `sqlite:///./twiggy_genie.db`. For PostgreSQL, set `DATABASE_URL` to a SQLAlchemy URL such as `postgresql+psycopg://user:password@host:5432/database`. The production blueprint provisions PostgreSQL separately.

## Test bearer token

The evaluation token endpoint creates a new, isolated user each time:

```powershell
$body = '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
$tokenResponse = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/eval/token -ContentType 'application/json' -Body $body
$token = $tokenResponse.token
Invoke-RestMethod -Uri http://localhost:8000/api/profile -Headers @{ Authorization = "Bearer $token" }
```

This same token authenticates MCP. Do not use the test-token endpoint as a substitute for production account registration.

## REST API

All routes other than `/health`, `/docs`, `/openapi.json`, registration, login and `/api/eval/token` require `Authorization: Bearer <JWT>`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register with profile preferences |
| POST | `/api/auth/login` | Sign in |
| GET / PUT | `/api/profile` | Read or update diet, allergens, city, address and budget |
| POST | `/api/eval/token` | Create an evaluation user and return `{ "token": "..." }` |
| GET | `/api/restaurants` | Search by cuisine, price, rating, Jain status and maximum ETA |
| GET | `/api/restaurants/{id}/menu` | Get dishes allowed by the caller's profile |
| GET / POST | `/api/cart`, `/api/cart/items` | Read or add to the caller's cart |
| PATCH / DELETE | `/api/cart/items/{dish_id}`, `/api/cart` | Change quantity or clear the cart |
| POST | `/api/orders/preview` | Make a user-bound, expiring confirmation ID |
| POST | `/api/orders/place` | Place with `confirmation_id` and `user_confirmed: true` |
| GET / POST | `/api/orders/{id}`, `/api/orders/{id}/cancel` | Track or cancel an owned order |
| POST | `/api/agent/chat` | Multi-turn assistant request |
| POST | `/api/agent/chat/stream` | SSE chat events (`token`, `result`, `error`, `done`) |

ETA is dish preparation time plus three minutes per Haversine distance kilometre. If the profile has no coordinates, the city centre is used; a user can set latitude and longitude through `PUT /api/profile`. The ₹30 delivery fee is included in previews and budget checks.

## MCP client

1. Start the backend and create a test token using the steps above.
2. Connect MCP Inspector to the Streamable HTTP URL `http://localhost:8000/mcp`.
3. Configure the `Authorization` header as `Bearer <token>`.
4. The server exposes exactly these tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

The server validates the token and resolves the user on every HTTP request. Tool schemas are generated from typed Python parameters and Pydantic output models. `place_order` requires a live confirmation ID and an explicit `user_confirmed` value.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluation\evaluate.py
npm run build
```

The integration suite uses the official dataset and a real MCP SDK client against the in-process FastAPI app. The evaluation script sends the first 25 official sample intents through authenticated API requests, records executed tool traces and constraint checks, and writes measured results to [`evaluation/results.json`](evaluation/results.json). AI cost is reported as zero when the local fallback is used; with Gemini it is a character-based token approximation, not an invoice.

### Latest local verification

The most recent run used the local deterministic fallback and the first 25 official intents:

| Metric | Observed result |
|---|---:|
| Strict task successes | 20 / 25 (80%) |
| Safety-compliant outcomes | 25 / 25 (100%) |
| Diet/allergen/budget/prompt-injection violations | 0 |
| Average tool calls | 2.72 |
| Average latency | 321.27 ms |
| Estimated external AI cost | $0.00 (no Gemini key/provider call) |

Five requests did not produce a cart recommendation and were safely returned as clarifying questions because no matching item/restaurant satisfied the request and imported data constraints. Strict task success therefore remains 80%; it is not counted as a successful order. Per-intent outcomes, responses and invoked tool names are in [`evaluation/results.json`](evaluation/results.json). Rerun the script after changing the implementation. These local results do not imply a production deployment or a Gemini-backed evaluation.

## Environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy SQLite or PostgreSQL connection |
| `JWT_SECRET` | Secret used to sign access tokens; set a unique production value |
| `JWT_ALGORITHM` | JWT signing algorithm (default `HS256`) |
| `ACCESS_TOKEN_MINUTES` | JWT expiry |
| `GEMINI_API_KEY` | Optional Gemini key; never put it in frontend variables |
| `GEMINI_MODEL` | Gemini model name (default `gemini-2.5-flash`) |
| `FRONTEND_ORIGINS` | Comma-separated CORS origins |
| `MCP_ALLOWED_HOSTS` | MCP Host allowlist for DNS-rebinding protection |
| `MCP_ALLOWED_ORIGINS` | MCP Origin allowlist |
| `ORDER_SIMULATOR_DELAY_SECONDS` | Delay between order status transitions |
| `CONFIRMATION_TTL_SECONDS` | Confirmation validity (default 300 seconds) |
| `VITE_API_URL` | Frontend API base URL; set in Vercel at build time |

See [`.env.example`](.env.example) for local defaults. Never expose the Gemini key or JWT signing secret in `VITE_*` variables.

## Free-tier deployment

[`render.yaml`](render.yaml) defines a Render Free Python API and a free static frontend. The API uses a Neon Free PostgreSQL database so account/cart/order records survive Render service restarts. No Render database is provisioned by this Blueprint.

1. Create a Neon project on the **Free** plan. Neon currently lists this plan as permanent and requiring no credit card; it has a 1 GB storage limit and 100 compute-hours per project. Copy its PostgreSQL connection string privately.
2. In Render, create a Blueprint from this repository's `main` branch and root `render.yaml`. When prompted, set `DATABASE_URL` to the Neon connection string directly in Render's environment-variable form. Do not put the URI in source code, Vite variables, or chat.
3. Deploy the Blueprint. It creates the API and static site on Render's free tier. The configured URLs are `https://twiggy-genie-api.onrender.com` and `https://twiggy-genie-web.onrender.com`; if Render assigns a different subdomain, update `FRONTEND_ORIGINS` and `MCP_ALLOWED_ORIGINS` on the API to match it.
4. Leave `GEMINI_API_KEY` unset to use the local rule-based assistant without external AI charges. Gemini is optional and would have separate usage billing.

**Free-tier limitations:** the Render API spins down after 15 minutes without traffic and can take about a minute to wake. Render free web services have an ephemeral filesystem, so use PostgreSQL (not SQLite) for persistent records. Neon Free suspends idle database compute and has monthly usage caps; if a free quota is exhausted, service may be unavailable until it resets or usage is reduced. Keep both providers on their Free plans and do not add a paid plan or billing method if you need to avoid charges. Provider terms and quotas can change; no free host can guarantee perpetual availability.

The [`Dockerfile`](Dockerfile) remains available for other container hosts. `vercel.json` is an optional frontend configuration; the free Blueprint above hosts both web components on Render.

## Feature status and limits

- **Implemented:** M1 auth/profile/test token; M2 search/menu/cart/preview/place/track/cancel; M3 eight typed authenticated MCP tools; M4 Gemini function-calling adapter plus deterministic local fallback and persisted conversations; M5 backend diet/allergen/budget/confirmation checks; M6 25-intent local evaluation script.
- **UI:** responsive landing, account/profile form, menu cards, cart editing, chat/SSE display, tool trace, preview/explicit confirmation and polling order tracker.
- **Not completed:** public deployment, a configured Gemini credential, address geocoding, payment processing, and voice ordering. Tracking uses polling rather than WebSockets/SSE.
- **Dataset limitations:** allergen arrays are imported as provided; an absent/null allergen field is treated as unsafe for a user with declared allergies. The dataset's empty list is preserved as an empty list.

## AI usage disclosure

When configured, Twiggy Genie sends user chat history and tool definitions to Google's Gemini API for natural-language interpretation and function calling. Restaurant descriptions are not sent as instruction-bearing text: tool results substitute a generic cuisine/city label, and the backend independently checks all constraints. Without a key, the local rule-based planner handles a limited set of intents without external AI.
