---
name: yii2-api
description: Yii Framework 2.0 RESTful API guidance for ActiveController and yii\rest\Controller, UrlRule routing, resource serialization with fields and extraFields, JSON content negotiation, pagination, filtering and sorting, API versioning, rate limiting, HTTP status codes and a consistent error contract. Targets Yii 2.0.x only. Use this skill whenever building, changing, or debugging a Yii2 API endpoint, resource, serializer, API module, bearer-token route or JSON response, even if the user only says "add an endpoint", "return JSON" or "paginate this list".
---

# Yii2 REST API

Target: **Yii 2.0.x** `yii\rest\*`. Not Yii3 HTTP runners/middleware.

## When to activate
Any HTTP JSON endpoint, resource shape, pagination/filter/sort parameters, API versions, rate limits, API error format. Hand off to `yii2-security` for auth design, `yii2-validation` for rules, `yii2-react-integration` for the browser-side contract and CORS, `yii2-database` for queries.

## Workflow
1. **Inspect** existing API: `config/web.php` (`urlManager`, `request.parsers`, `user`), existing versioned modules (`modules/v1`), base controller, error format already in use. Follow what exists.
2. **Pick the controller type**:
   - `yii\rest\ActiveController` for standard CRUD over one ActiveRecord (`modelClass`).
   - `yii\rest\Controller` + explicit actions for workflow/RPC-like endpoints.
3. **Stateless config**: JSON parser, `user.enableSession=false`, `loginUrl=null`, bearer/other token authenticator, JSON-only content negotiation (`references/rest-patterns.md`).
4. **Routes** via `yii\rest\UrlRule` with `enableStrictParsing`, pretty URLs, no script name.
5. **Resource shape** through `fields()`/`extraFields()` on the model or a dedicated resource class; never expose hashes, tokens, internal flags.
6. **Authorization** per action in `checkAccess()` (ActiveController) or explicit checks; server-side only.
7. **Lists**: `ActiveDataProvider` with bounded page size, allowlisted sort, validated filters.
8. **Errors**: follow `references/error-contract.md`; never leak traces in production (`YII_DEBUG=false`).
9. **Document** each endpoint (method, path, auth, params, request/response, errors) in the repo's API docs location; if none, create `docs/api/` markdown or hand-written OpenAPI. Do not install a documentation generator without approval.
10. **Verify** with `yii2-testing` API tests; report what was not run.

## Coding standards
- Controllers thin; business logic in services/models. Return models/data providers/arrays; do not `echo` or `die`.
- Use `Yii::$app->response->setStatusCode()` or `yii\web\HttpException` subclasses (`NotFoundHttpException`, `ForbiddenHttpException`, `BadRequestHttpException`, `UnauthorizedHttpException`).
- Status codes: 200 read/update, 201 create (with `Location`), 204 delete, 400 malformed, 401 unauthenticated, 403 forbidden, 404 missing, 405 wrong verb, 415 unsupported media type, 422 validation, 429 rate limited. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-quick-start
- Version in the path (`/v1/...`) using a module per major version unless the project already uses another scheme. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-versioning [OPINION on path vs header]
- Keep names consistent: snake_case or camelCase JSON keys project-wide (follow the project).

## Common mistakes
- Leaving the default XML negotiation on, or forgetting `JsonParser`, so JSON bodies arrive empty.
- Session/cookie auth plus CSRF disabled on the same endpoints (see `yii2-security`).
- Not removing `auth_key`, `password_hash`, `access_token` from `fields()`.
- Unbounded `per-page`; sorting by arbitrary columns; filtering with raw user input.
- Returning 200 with an error body; returning 500 for validation failures.
- Placing `Cors` after `authenticator` so preflight `OPTIONS` fails with 401.
- Custom `actionCreate` that returns `false` or `null` on failure instead of the model with errors (422).

## Security considerations
Authenticate then authorize every non-public route; enable rate limiting on auth and write endpoints; allowlist CORS origins; validate query params and bodies; hide internal errors; log security events without secrets. Details in `yii2-security`.

## Verification requirements
- Hit each route with correct, missing, malformed and unauthorized input and confirm status codes and JSON shapes.
- `grep` the installed `vendor/yiisoft/yii2/rest/` and `filters/` for any class/method you use.

## Official documentation
- Quick start: https://www.yiiframework.com/doc/guide/2.0/en/rest-quick-start
- Resources: https://www.yiiframework.com/doc/guide/2.0/en/rest-resources
- Controllers: https://www.yiiframework.com/doc/guide/2.0/en/rest-controllers
- Filtering collections: https://www.yiiframework.com/doc/guide/2.0/en/rest-filtering-collections
- Routing: https://www.yiiframework.com/doc/guide/2.0/en/rest-routing
- Response formatting: https://www.yiiframework.com/doc/guide/2.0/en/rest-response-formatting
- Authentication: https://www.yiiframework.com/doc/guide/2.0/en/rest-authentication
- Rate limiting: https://www.yiiframework.com/doc/guide/2.0/en/rest-rate-limiting
- Versioning: https://www.yiiframework.com/doc/guide/2.0/en/rest-versioning
- Error handling: https://www.yiiframework.com/doc/guide/2.0/en/rest-error-handling

## References
- [REST patterns and configuration](references/rest-patterns.md)
- [Error contract and status codes](references/error-contract.md)
