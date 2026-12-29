# Frontend-Backend API Contract (`v2.0.0`)

Base URL: `VITE_API_BASE_URL` (default `http://localhost:8000/api`)
JSON Field Convention: `camelCase` on all request/response models via Pydantic `CamelModel` (accepts `snake_case` or `camelCase` via `populate_by_name=True`).

## Authentication & Error Format

- **Header**: `Authorization: Bearer <access_token>` (accepts Supabase Auth RS256/ES256/HS256 JWTs and backend-issued `type="access"` HS256 JWTs; refresh tokens are rejected on protected routes).
- **Guest Chat Header**: `X-Chat-Session: <sessionId>` for anonymous conversation continuity.
- **Standard Error Payload**:
  ```json
  {
    "detail": "Human-readable error description",
    "errors": [],
    "path": "/api/...",
    "requestId": "a1b2c3d4e5f6"
  }
  ```
- **Common Status Codes**: `200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`, `503`.

## Endpoints

### System
- `GET /api/health` → `200` `{ status, service, version, environment }`
- `GET /api/health/ready` → `200` `{ status: "ready", database: "connected" }` | `503`

### Authentication (`/api/auth`)
- `POST /api/auth/register` (rate-limited `10/min`) → `201` `{ user, token, refreshToken }`
  - Body: `{ name, email, password, phone?, state? }` (server always assigns `role: "citizen"`; supplying privileged `role` returns `422`).
- `POST /api/auth/login` (rate-limited `10/min`) → `200` `{ user, token, refreshToken }`
- `POST /api/auth/refresh` (rate-limited `10/min`) → `200` `{ accessToken, refreshToken, tokenType: "bearer" }` (rotates refresh token; replay revokes token family).
- `POST /api/auth/supabase/sync` (rate-limited `10/min`, Bearer Supabase JWT) → `200` `UserResponse`
- `POST /api/auth/forgot-password` (rate-limited `10/min`) → `200` `{ status, message }` | `503` if Supabase Auth unconfigured
- `GET /api/auth/me` (Authenticated) → `200` `UserResponse`
- `POST /api/auth/logout` (Authenticated) → `200` `{ status, message }` (revokes access `jti` + optional `refreshToken`)

### Government Services (`/api/services`)
- `GET /api/services` (`q?, category?, active_only=true, skip=0, limit=50, sort_by=popular`) → `200` `ServiceResponse[]`
- `GET /api/services/search` (`q, category?, skip=0, limit=50`) → `200` `ServiceResponse[]`
- `GET /api/services/categories` → `200` `string[]`
- `GET /api/services/{service_id}` → `200` `ServiceResponse` | `404`
- `GET /api/services/{service_id}/documents` → `200` `DocumentResponse[]` (via `service_documents` relational join)
- `GET /api/services/{service_id}/guidance` → `200` `ServiceGuidanceResponse` | `404`
- `POST /api/services` (Admin) → `201` `ServiceResponse`
- `PUT /api/services/{service_id}` (Admin) → `200` `ServiceResponse` | `404`
- `DELETE /api/services/{service_id}` (Admin) → `200` `{ status, message }`

### Document Requirements (`/api/documents`)
- `GET /api/documents` (`q?, category?, active_only=true, skip=0, limit=100`) → `200` `DocumentResponse[]`
- `GET /api/documents/{document_id}` → `200` `DocumentResponse` | `404`
- `POST /api/documents` (Admin) → `201` `DocumentResponse`
- `PUT /api/documents/{document_id}` (Admin) → `200` `DocumentResponse`
- `DELETE /api/documents/{document_id}` (Admin) → `200` `{ status, message }`

### Service Centers (`/api/centers`)
- `GET /api/centers/detect-location` → `200` `{ detected, source, city, state, pincode, lat, lng, label }`
- `GET /api/centers` (`type?, city?, state?, q?, latitude?, longitude?, active_only=true, skip=0, limit=100`) → `200` `CenterResponse[]`
- `GET /api/centers/nearby` (`latitude, longitude, radius=25, type?`) → `200` `CenterResponse[]` (SQL bounding-box + Haversine sort)
- `GET /api/centers/{center_id}` → `200` `CenterResponse` | `404`
- `POST /api/centers` (Admin) → `201` `CenterResponse`
- `PUT /api/centers/{center_id}` (Admin) → `200` `CenterResponse`
- `DELETE /api/centers/{center_id}` (Admin) → `200` `{ status, message }`

### AI Chatbot (`/api/chatbot`)
- `POST /api/chatbot/message` & `POST /api/chatbot/query` (rate-limited `30/min`, optional Bearer or `X-Chat-Session`, optional `latitude`, `longitude`, `radiusKm`, `locationQuery`) → `200` `{ answer, language, sources, disclaimer, conversationId, sessionId?, suggestedActions, nearbyCenters, locationStatus?, source, providerUsed?, keySlotUsed?, modelUsed?, fallbackUsed }` | `503` if all configured AI slots fail | `502` on non-retryable upstream validation error
- `GET /api/chatbot/conversations` (Authenticated) → `200` `ChatConversationDetail[]`
- `GET /api/chatbot/conversations/{conversation_id}` (Owner or matching `X-Chat-Session`) → `200` | `403` | `404`
- `DELETE /api/chatbot/conversations/{conversation_id}` (Owner or matching `X-Chat-Session`) → `200` | `403` | `404`

### Users & Bookmarks (`/api/users`)
- `GET /api/users/me` (Authenticated) → `200` `UserResponse`
- `PUT /api/users/me` (Authenticated) → `200` `UserResponse`
- `GET /api/users/saved-services` (Authenticated) → `200` `{ savedServiceIds }`
- `POST /api/users/saved-services/{service_id}` (Authenticated) → `200` `{ savedServiceIds }` | `404`
- `DELETE /api/users/saved-services/{service_id}` (Authenticated) → `200` `{ savedServiceIds }`

### Admin Management (`/api/admin`, Admin role required)
- `GET /api/admin/stats` → `200` `AdminStats` (real PostgreSQL aggregations)
- `GET /api/admin/ai-status` → `200` `AIProvidersStatusResponse` (sanitized Gemini Key 1..10 health & per-slot telemetry)
- `GET /api/admin/logs` (`limit=50, skip=0, action?, entity_type?`) → `200` `AuditLogResponse[]`
- `GET /api/admin/users` (`q?, role?, skip=0, limit=50`) → `200` `UserResponse[]`
- `PATCH /api/admin/users/{user_id}/role` (`{ role: "citizen" | "admin" }`) → `200` `UserResponse` | `400` | `404`
- `PATCH /api/admin/users/{user_id}/status` (`{ isActive: boolean }`) → `200` `UserResponse` | `400` | `404`

