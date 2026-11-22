---
name: yii2-react-integration
description: Guidance for integrating a React frontend with a Yii Framework 2.0 REST backend as independently deployed applications, covering JSON contracts, authentication boundaries, CORS, error and validation-error handling, pagination contracts, API documentation, a typed React API client and separation of backend and frontend responsibilities. Use this skill whenever a React (or other SPA) frontend calls a Yii2 API, when mapping Yii2 422 validation errors to form fields, configuring CORS between a Vite or CRA dev server and Yii2, or defining the request and response contract between them, even if the user only says "connect my React form to the API" or "CORS error".
---

# Yii2 and React integration

Target backend: **Yii 2.0.x REST**. Frontend: React (any build tool). Do not assume Yii2 serves the React app; default to independent deployment (separate origin or reverse-proxy path). Serving a built SPA from Yii2 `web/` is an option only if the user asks.

## When to activate
Browser-side calls to a Yii2 API, contract design, CORS, token handling in the SPA, mapping validation errors, pagination UI contract, API docs. Backend mechanics live in `yii2-api`, `yii2-security`, `yii2-validation`; this skill owns the **boundary**.

## Responsibilities
- **Backend (Yii2)**: authentication, authorization, validation (authoritative), persistence, business rules, error contract, pagination metadata, CORS allowlist, rate limits.
- **Frontend (React)**: presentation, UX validation hints, state, retries, mapping server errors to fields, token/session handling on the client, never authorization decisions.

## Workflow
1. **Inspect both sides**: the API's existing contract (routes, auth, error format, pagination headers/envelope) and the frontend's HTTP client, state/form libs, env config, dev server proxy. Do not introduce a new form or HTTP library; use what exists.
2. **Decide the auth boundary** (`references/contracts.md`): bearer token in an `Authorization` header vs httpOnly cookie session. State the tradeoff and CSRF/CORS consequences before implementing.
3. **Fix the contract** (paths, JSON field names, error shape, pagination) and write it down in the API docs before coding clients.
4. **Configure CORS** server-side (`yii2-security` references) with exact origins from env; for local dev prefer the frontend dev-server proxy to avoid CORS.
5. **Implement the client** using the typed fetch wrapper pattern (`references/react-client.md`), centralizing base URL, auth header, error parsing.
6. **Map validation errors** (422) to form fields; show non-field errors separately.
7. **Test the boundary**: contract tests on Yii2 side (`yii2-testing`), component/integration tests on React side with mocked responses that match the documented contract.
8. **Verify** and report what was not run (browser, server).

## Coding standards
- One API client module; no scattered `fetch` calls. Base URL from build-time env (`VITE_API_URL` or equivalent), never hardcoded.
- JSON keys consistent end to end (match what Yii2 returns; do not silently rename per call).
- Parse pagination from `X-Pagination-*` headers (default Yii2) or the envelope the project chose; expose them via CORS `Access-Control-Expose-Headers`.
- Treat the server error format as the source of truth; a single `ApiError` class carries `status`, `message`, `fieldErrors`.
- Never put secrets in frontend env vars; they ship to the browser.

## Common mistakes
- `CORS error` blamed on React when the real cause is preflight `OPTIONS` returning 401 (Cors filter after authenticator) or missing `Authorization` in allowed headers.
- Wildcard origin with credentials; or reflecting arbitrary Origin.
- Pagination headers invisible to JS because not exposed.
- Assuming 422 body is an object keyed by field; Yii2's default is an **array of `{field, message}`** (convert it once, in the client).
- Storing long-lived bearer tokens in `localStorage` without weighing XSS risk.
- Frontend-only role checks; hiding a button is not authorization.
- Treating 401 and 403 the same (401: re-authenticate; 403: show forbidden).

## Security considerations
Decide token storage deliberately (XSS vs CSRF tradeoff). Use HTTPS everywhere outside local dev. Keep CORS allowlists exact. Do not log tokens. Escape in React by default; avoid `dangerouslySetInnerHTML` with API data unless sanitized. See `yii2-security`.

## Verification requirements
- Exercise preflight (`OPTIONS`) with curl and confirm headers; send a 422 and confirm field mapping; confirm 401 flow; confirm pagination headers are readable from the browser.
- State which of these were not run.

## Official documentation
- REST controllers (incl. CORS): https://www.yiiframework.com/doc/guide/2.0/en/rest-controllers
- REST response formatting: https://www.yiiframework.com/doc/guide/2.0/en/rest-response-formatting
- REST authentication: https://www.yiiframework.com/doc/guide/2.0/en/rest-authentication
- REST error handling: https://www.yiiframework.com/doc/guide/2.0/en/rest-error-handling
- REST resources (pagination): https://www.yiiframework.com/doc/guide/2.0/en/rest-resources

## References
- [Contracts, auth boundary, CORS, docs](references/contracts.md)
- [React API client and form error mapping](references/react-client.md)
