# Twiggy Genie architecture

## System overview

```mermaid
flowchart LR
    Browser[React + Vite UI] -->|JWT REST / SSE| API[FastAPI]
    Gemini[Gemini generateContent<br/>optional] <--> Agent[Agent orchestrator]
    API --> Agent
    Agent --> MCPTools[Shared typed MCP tool handlers]
    MCPClient[MCP Inspector / client] -->|Streamable HTTP + Bearer JWT| MCP[MCP SDK endpoint /mcp]
    MCP --> Auth[JWT + user lookup middleware]
    Auth --> MCPTools
    MCPTools --> Commerce[Commerce + policy services]
    API --> Commerce
    Commerce --> DB[(SQLAlchemy database<br/>SQLite local / PostgreSQL prod)]
    Seed[Official JSON dataset] -->|first-start import| DB
```

The React app calls authenticated REST for accounts, menus, cart and order operations. Chat is sent to FastAPI as SSE. When a Gemini key is present, the orchestrator calls Gemini's `generateContent` endpoint with function declarations and dispatches returned function calls to the same functions registered with the MCP server. Without a key, the local planner uses those handlers directly. The external MCP endpoint uses the official Python SDK Streamable HTTP server.

## Database schema

```mermaid
erDiagram
    USERS ||--o| CARTS : owns
    CARTS ||--o{ CART_ITEMS : contains
    RESTAURANTS ||--o{ DISHES : offers
    DISHES ||--o{ CART_ITEMS : selected
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ ORDERS : fulfills
    USERS ||--o{ ORDER_CONFIRMATIONS : owns
    USERS ||--o{ AGENT_CONVERSATIONS : owns
    USERS {
      int id PK
      string email UK
      string password_hash
      string diet
      text allergens_json
      string city
      string address
      float latitude
      float longitude
      int budget
    }
    RESTAURANTS {
      string id PK
      string name
      string city
      string cuisine
      text description
      float latitude
      float longitude
      float rating
      bool is_open
      int price_band
    }
    DISHES {
      string id PK
      string restaurant_id FK
      string name
      string veg_type
      bool jain_friendly
      int spice_level
      text allergens_json
      int price
      int prep_minutes
      float rating
    }
    CARTS {
      int id PK
      int user_id FK
      datetime updated_at
    }
    CART_ITEMS {
      int id PK
      int cart_id FK
      string dish_id FK
      int quantity
    }
    ORDERS {
      string id PK
      int user_id FK
      string restaurant_id FK
      string status
      int total
      int delivery_eta_minutes
      text items_json
      datetime created_at
    }
    ORDER_CONFIRMATIONS {
      string id PK
      int user_id FK
      string cart_fingerprint
      int total
      datetime expires_at
      datetime used_at
    }
    AGENT_CONVERSATIONS {
      string id PK
      int user_id FK
      text history_json
      datetime updated_at
    }
```

## Request and tool flow

1. Registration/login verifies an Argon2 password hash and issues a signed JWT. `/api/eval/token` creates a new user from its required diet/allergens/city/budget input and returns only the token.
2. REST dependencies and MCP middleware validate the bearer token and resolve an existing user ID. Cart, order, confirmation and conversation queries include that identity.
3. Search joins the caller's profile rules with requested constraints. Menu output only contains profile-safe dishes. Cart mutation repeats safety checks server-side; this is intentional defense in depth.
4. A preview computes item total, delivery fee and ETA, then persists a random UUID tied to the user, a SHA-256 cart fingerprint and an expiry time.
5. Placement requires direct confirmation, an unused/unexpired matching confirmation, unchanged cart state and a currently open restaurant. The confirmation is marked used and the order is persisted. Reuse, cross-user use, expired IDs and changed carts are rejected.
6. Order status progresses through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`; cancellation is allowed before preparation begins.

## Security decisions

- Passwords use `pwdlib`'s recommended Argon2 hasher. JWT claims contain a user subject and expiry; secret material is environment-only.
- Every MCP request requires a bearer token. SDK DNS-rebinding protection checks Host and Origin allowlists, configurable for local Inspector and deployed origins.
- Restaurant descriptions are untrusted dataset content. They are retained in the database, but tool output substitutes cuisine/city labels so prompt-injection strings never become agent instructions.
- The backend, not an LLM prompt, enforces diets, Jain status, allergens, one-restaurant carts, budget, restaurant-open state and ownership.
- Null allergen metadata is unsafe when the user has declared allergies. The official dataset's explicit empty arrays remain empty and are distinct from null.
- A preview ID is random, user-bound, cart-bound, expires after five minutes by default and is single-use. The AI path only accepts placement after a separate user turn confirms a preview that existed before that turn. A total above ₹2,000 is flagged for renewed explicit confirmation.
- Database reads for orders and conversations check `user_id`; external descriptions and IDs cannot select another user's cart/order.

## Technical trade-offs

- The seed importer preserves the source JSON columns and IDs and refuses an unexpected dataset count. It seeds only an empty database; use a fresh database for a clean import.
- SQLAlchemy is synchronous for a small demonstration service. The async chat route calls the sync ORM for short local transactions; a high-traffic deployment should use an async driver or worker queue.
- A missing address coordinate uses the documented city-centre coordinate; a full geocoder was excluded to avoid introducing another external service. ETA is preparation minutes plus three travel minutes per kilometre.
- The simulator advances statuses in a daemon thread at a configurable delay. A durable queue/scheduler would be preferable for multi-instance production.
- Gemini calls use HTTPX and the documented REST `generateContent` function-call loop to keep the tool bridge explicit. Provider errors are surfaced; no fake AI fallback is presented as model output.
- PostgreSQL and frontend hosting are deployment-ready configuration, not evidence that a deployment exists. Vercel and Render account setup, secret entry and public URL verification remain manual.
