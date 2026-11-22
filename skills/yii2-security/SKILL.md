---
name: yii2-security
description: Yii Framework 2.0 application security guidance covering authentication with IdentityInterface, sessions, password hashing, RBAC with authManager, AccessControl and VerbFilter, CSRF, XSS, SQL injection, secure cookies, secret management, CORS, API token lifecycle and a security audit checklist. Targets Yii 2.0.x only. Use this skill whenever touching login, users, passwords, tokens, roles, permissions, access rules, cookies, CORS, secrets or any security review of a Yii2 app, even if the user only says "protect this route", "add admin only" or "is this safe".
---

# Yii2 Security

Target: **Yii 2.0.x**. Server-side enforcement only; frontend checks are UX, never security.

Version note: Yii 2.0.55 includes a security fix (CVE-2026-39850, isolation of variables in `View::renderPhpFile()` and `ErrorHandler::renderFile()`). Confirm the project resolves to 2.0.55 or later in `composer.lock`; report, do not silently upgrade. [YII ✔] https://www.yiiframework.com/news/802/yii-2-0-55

## When to activate
Authentication, authorization, user/identity classes, password or token handling, cookies/sessions, CSRF, CORS, XSS/SQLi review, secrets, security audit. Pair with `yii2-api` for token APIs and `yii2-react-integration` for browser boundaries.

## Workflow
1. **Inspect** `user` component, identity class, `authManager`, `request` config, existing filters, how the frontend authenticates (cookie session vs bearer token), CORS setup, where secrets come from.
2. **Define the trust model**: who calls (browser session, SPA with token, machine client), what must be protected, which routes are public. Write it down in your response.
3. **Authenticate** (`references/authn-authz.md`), then **authorize** every protected action separately.
4. **Apply the matching CSRF/CORS stance** to the architecture (cookie-session needs CSRF; bearer-token stateless API does not rely on cookies).
5. **Handle secrets via environment/secret store**; check nothing sensitive is committed or logged.
6. **Run the audit checklist** (`references/audit-checklist.md`) for non-trivial changes.
7. **Verify** with negative tests (anonymous, wrong user, wrong role, expired token).

## Coding standards
- Hash passwords only with `Yii::$app->security->generatePasswordHash()` and verify with `validatePassword()`; never MD5/SHA1/own schemes. Store only the hash.
- Random values via `Yii::$app->security->generateRandomString()` / `generateRandomKey()`.
- Access control via `yii\filters\AccessControl` rules or `Yii::$app->user->can()`; deny by default (`['allow' => false]` catch-all or explicit allow-lists).
- Output encoding with `Html::encode()`; `HtmlPurifier` only for intentionally rich HTML.
- Parameterized queries always (`yii2-database`).
- Do not echo secrets in logs, exceptions, or API responses.

## Common mistakes
- Checking permission only in the view or the frontend.
- `AccessControl` rule order mistakes (first match wins).
- Returning different errors for "user not found" vs "wrong password" (account enumeration); no throttling on login.
- Disabling CSRF globally while still using cookie sessions.
- `Access-Control-Allow-Origin: *` together with credentials, or reflecting any `Origin`.
- Storing API tokens in plaintext or never expiring/rotating them.
- Committing `cookieValidationKey`, DB passwords or `.env` files.
- Using `unserialize` or `eval` on user data; trusting `X-Forwarded-*` without configuring trusted proxies.

## Security considerations
This skill is the security baseline for all others. Escalate and stop if a request would weaken a control (e.g. "turn off CSRF everywhere", "hardcode the key"): explain the risk and propose the narrowest alternative.

## Verification requirements
- Tests for 401/403 on each protected route, privilege escalation attempts, mass-assignment attempts, expired/revoked tokens.
- `composer audit` if Composer is available and the project allows it; report if it cannot run (needs network). [OPINION]
- Confirm APIs used exist: `ls vendor/yiisoft/yii2/filters/`, `ls vendor/yiisoft/yii2/rbac/`.

## Official documentation
- Security overview: https://www.yiiframework.com/doc/guide/2.0/en/security-overview
- Authentication: https://www.yiiframework.com/doc/guide/2.0/en/security-authentication
- Authorization: https://www.yiiframework.com/doc/guide/2.0/en/security-authorization
- Passwords: https://www.yiiframework.com/doc/guide/2.0/en/security-passwords
- Cryptography: https://www.yiiframework.com/doc/guide/2.0/en/security-cryptography
- Best practices: https://www.yiiframework.com/doc/guide/2.0/en/security-best-practices
- REST authentication: https://www.yiiframework.com/doc/guide/2.0/en/rest-authentication
- Report a Yii security issue: https://www.yiiframework.com/security

## References
- [Authentication, sessions, RBAC, tokens, CORS](references/authn-authz.md)
- [Security audit checklist](references/audit-checklist.md)
