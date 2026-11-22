# Yii2 security audit checklist

Mark each item PASS / FAIL / N-A / NOT-CHECKED with evidence (file:line or command output). Do not mark PASS without evidence. Sources: https://www.yiiframework.com/doc/guide/2.0/en/security-best-practices and the other `security-*` guide pages. [YII ⚠ recalled structure]

## Dependencies and config
- [ ] `composer.lock` resolves `yiisoft/yii2` to 2.0.55 or later (CVE-2026-39850 fix) [YII ✔ https://www.yiiframework.com/news/802/yii-2-0-55]
- [ ] `composer audit` run, or reported as not run
- [ ] `YII_DEBUG=false` and `YII_ENV=prod` in production; no `gii`/`debug` modules enabled in prod
- [ ] `cookieValidationKey` from env, not committed
- [ ] No secrets in repo history, Dockerfile, compose file, or logs
- [ ] Error pages/JSON do not leak traces or class names

## Authentication
- [ ] Passwords hashed with `Security::generatePasswordHash`
- [ ] Generic login failure messages; throttling/lockout on login and reset
- [ ] Reset/verification tokens random, single-use, expiring
- [ ] Session/identity cookies `httpOnly`, `secure` (HTTPS), `sameSite`
- [ ] Session id regenerated on login; logout invalidates session/tokens
- [ ] API tokens stored hashed, expiring, revocable

## Authorization
- [ ] Every non-public action has `AccessControl`/`checkAccess()`/RBAC check
- [ ] Object-level checks (ownership) present, not just role checks (IDOR)
- [ ] Privileged attributes not mass-assignable
- [ ] VerbFilter or route verbs restrict state changes

## Input and output
- [ ] All input validated by rules; lengths/array sizes bounded
- [ ] All SQL parameterized; dynamic identifiers allowlisted
- [ ] Output encoded; user HTML purified
- [ ] File uploads: size, extension + MIME validated, stored outside web root, random names
- [ ] No `unserialize`/`eval`/shell calls with user data; any `exec` uses allowlisted args

## Transport and browser
- [ ] CSRF enabled for cookie-authenticated routes
- [ ] CORS origins allowlisted; no wildcard with credentials; OPTIONS handled before auth
- [ ] Security headers set at proxy or filter (HSTS, X-Content-Type-Options, CSP, frame protection) [OPINION]
- [ ] Trusted-proxy headers configured so scheme/IP are correct

## Operations
- [ ] DB role least-privilege; PostgreSQL not exposed publicly
- [ ] Rate limiting on auth and write endpoints [YII ✔ for identity-based limiter]
- [ ] Security events logged without secrets
- [ ] Backups and persistent volumes preserved

## Report format
Findings table: ID, severity, location, evidence, fix, status. List unchecked items and why (no DB, no network, no runtime).
