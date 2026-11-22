# Error contract and status codes (Yii 2.0 REST)

Labels/status as in `rest-patterns.md`. Guide: https://www.yiiframework.com/doc/guide/2.0/en/rest-error-handling

## Framework behavior (recalled, confirm with a live request)
- `HttpException` subclasses become JSON with fields `name`, `message`, `code`, `status`, and (for some) `type`; with `YII_DEBUG` on, a `previous`/trace may be included. [YII ⚠]
- A model with errors returned from an action is serialized as HTTP 422 with an array of `{field, message}` objects. [YII ⚠] (confirm: `grep -n "422" vendor/yiisoft/yii2/rest/Serializer.php`)
- 401 responses from `HttpBearerAuth` carry a `WWW-Authenticate` header. [YII ⚠]

## Project contract (recommended, [OPINION])
Pick ONE of these and use it everywhere; record it in the API docs.

A. Keep Yii's defaults (least code, friendly to Yii tooling):
```json
// 422
[{"field": "email", "message": "Email is not a valid email address."}]
// 404
{"name": "Not Found", "message": "Object not found: 7", "code": 0, "status": 404, "type": "yii\\web\\NotFoundHttpException"}
```
Note the `type` key exposes an internal class name; strip it in production (see below).

B. Uniform envelope (friendlier to typed frontends):
```json
{"error": {"status": 422, "code": "validation_failed", "message": "Validation failed.",
           "fields": {"email": ["Email is not a valid email address."]}}}
```
Implement via `response->on(Response::EVENT_BEFORE_SEND, ...)` or a custom `ErrorHandler` subclass registered as the `errorHandler` component. Keep the transformation in one place. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/runtime-handling-errors

## Production hygiene
- `YII_DEBUG=false`, `YII_ENV=prod` in production entry scripts/env. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/tutorial-performance-tuning
- Never return exception messages from unexpected `Throwable`s; log them and return a generic 500 body with a correlation id. [OPINION]
- Log with `Yii::error($e, __METHOD__)`; never log passwords, tokens, or Authorization headers. [OPINION]

## Status code decisions
| Situation | Code |
|---|---|
| Body not valid JSON / bad param type | 400 |
| Missing/invalid token | 401 |
| Authenticated but not allowed | 403 |
| Unknown id/route | 404 |
| Verb not allowed on route | 405 |
| Rule failures (required, format, unique) | 422 |
| Duplicate caught by DB constraint | 409 or 422 (choose one, document it) |
| Rate limited | 429 (Yii: `TooManyRequestsHttpException`) ✔ |
| Unexpected failure | 500 (generic body) |
