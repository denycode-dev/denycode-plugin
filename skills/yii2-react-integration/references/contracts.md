# Contracts between Yii2 REST and React

Labels: [YII] [OPINION] [WEB] (browser/web platform behavior). Status: ✔ opened, ⚠ recalled; verify with real requests.

## Contents
1. Contract elements to fix in writing
2. Authentication boundary options
3. CORS
4. Pagination contract
5. Error and validation contract
6. API documentation
7. Deployment topologies

## 1. Contract elements to fix in writing
Base path/version (`/v1`), resource names (Yii `UrlRule` pluralizes by default [YII ⚠]), JSON key style, date format (ISO 8601 with offset; PostgreSQL `timestamptz`), id type, null vs omitted, enum values, error shape, pagination shape, auth scheme, rate-limit headers. Record in `docs/api/` (see §6).

## 2. Authentication boundary options
| Option | How | Pros | Cons / requirements |
|---|---|---|---|
| Bearer token header | `Authorization: Bearer <t>`; Yii `HttpBearerAuth`; stateless | No CSRF exposure; simple CORS (no credentials) | Token held in JS memory/storage: XSS risk; need refresh/revocation design |
| Cookie session (same site) | httpOnly, Secure, SameSite cookie; Yii sessions | JS cannot read cookie | CSRF protection required; CORS with credentials needs exact origin; SameSite across subdomains/ports needs care |
Choose per architecture; default recommendation for an independently hosted SPA with its own origin is bearer tokens with short expiry, held in memory, plus refresh handled server-side. [OPINION] Do not use `QueryParamAuth` for SPA tokens (tokens leak into logs/history). [YII ⚠ https://www.yiiframework.com/doc/guide/2.0/en/rest-authentication]
Yii side details: `yii2-security/references/authn-authz.md` (token lifecycle, CORS filter order).

## 3. CORS
- Browsers send a preflight `OPTIONS` for non-simple requests (custom `Authorization` header, JSON content type). The server must answer it without requiring auth. [WEB ⚠] https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS
- Yii: `yii\filters\Cors` before `authenticator`, with `authenticator['except'] = ['options']`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-controllers
- Allow exact origins (e.g. `https://app.example.com`); list from env. Add `Authorization`, `Content-Type` to allowed request headers. Credentials flag only for cookie auth, and never with `*`. [WEB ⚠]
- Expose pagination/rate-limit headers: `Access-Control-Expose-Headers: X-Pagination-Total-Count, X-Pagination-Page-Count, X-Pagination-Current-Page, X-Pagination-Per-Page, X-Rate-Limit-Remaining, X-Rate-Limit-Reset`. Without it JS cannot read them. [WEB ⚠] [YII ✔ rate-limit header names via https://www.yiiframework.com/doc/guide/2.0/en/rest-rate-limiting]
- Local dev: use the dev server proxy (e.g. Vite `server.proxy` → Yii2 URL) so the browser sees one origin. [OPINION]
- Production: either same-origin via reverse proxy (`/api` → Yii2) or CORS with allowlist. [OPINION]

## 4. Pagination contract
- Yii default: request `?page=2&per-page=20&sort=-created_at`; response headers `X-Pagination-*` plus `Link`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-resources
- Envelope option: `collectionEnvelope = 'items'` gives `{items, _links, _meta{totalCount,pageCount,currentPage,perPage}}`. [YII ⚠] Choose one; the React client reads whichever the contract says.
- Page numbers are 1-based in Yii. [YII ⚠]
- Backend bounds `per-page`; frontend never assumes it can request unlimited rows. [OPINION]

## 5. Error and validation contract
| Status | Body (Yii default) | React behavior |
|---|---|---|
| 400 | `{name,message,code,status}` | show generic error |
| 401 | same | clear token, go to login |
| 403 | same | show forbidden state |
| 404 | same | show not-found state |
| 422 | `[{"field":"email","message":"..."}]` | map to field errors |
| 429 | same + rate-limit headers | back off using `X-Rate-Limit-Reset` |
| 5xx | generic | show retry/generic message |
[YII ⚠ shapes; ✔ 429/headers] https://www.yiiframework.com/doc/guide/2.0/en/rest-error-handling
Keep field names equal to JSON request keys so form field names map 1:1. [OPINION] If the project adopted a custom envelope (see `yii2-api/references/error-contract.md`), update the table and the client in one change.

## 6. API documentation
- Minimum per endpoint: method + path, auth, params (type, required, bounds), request body, success response, error responses, example.
- Yii2 has no official OpenAPI generator in the guide index checked; maintain `docs/api/openapi.yaml` or markdown by hand, or use a third-party generator only after user approval and compatibility check. [YII ✔ guide index lists only yii2-apidoc, for PHP API docs] https://www.yiiframework.com/doc/guide/2.0/en
- Keep docs next to the code and update in the same change as the endpoint.

## 7. Deployment topologies
1. Separate origins (SPA on CDN/static host, API on `api.` host): CORS + bearer tokens.
2. Same origin via reverse proxy: no CORS, cookie sessions feasible.
3. SPA built and served from Yii2 `web/`: only if requested; mind route fallback to `index.html` and asset caching. [OPINION]
Do not couple frontend deploys to backend releases unless the contract is versioned. [OPINION]
