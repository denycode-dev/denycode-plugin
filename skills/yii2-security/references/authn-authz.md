# Authentication, authorization, tokens, cookies, CORS (Yii 2.0)

Labels: [YII] [PHP] [PG] [OPINION]. Status: ✔ opened, ⚠ recalled; confirm in `vendor/yiisoft/yii2/{web,filters,rbac,base}/`.

## Contents
1. IdentityInterface
2. Passwords
3. Sessions and cookies
4. Authorization (AccessControl, VerbFilter, RBAC)
5. CSRF and XSS
6. Token lifecycle (API)
7. CORS
8. Secrets

## 1. IdentityInterface
`yii\web\IdentityInterface` requires `findIdentity($id)`, `findIdentityByAccessToken($token, $type = null)`, `getId()`, `getAuthKey()`, `validateAuthKey($authKey)`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-authentication
Register as `'user' => ['identityClass' => 'app\models\User']`. Filter inactive users in `findIdentity()`.

## 2. Passwords
```php
$user->password_hash = Yii::$app->security->generatePasswordHash($plain);   // store hash only
if (!Yii::$app->security->validatePassword($plain, $user->password_hash)) { /* generic failure */ }
```
[YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-passwords . Yii uses PHP's `password_hash` (bcrypt by default); `Security::$passwordHashCost` can be raised. Rehash on login if cost changed. [YII ⚠ + PHP] https://www.php.net/manual/en/function.password-hash.php Same error and timing class for unknown user and wrong password. [OPINION]

## 3. Sessions and cookies
- Cookie-session web apps: `request.cookieValidationKey` required (long random, from env), `user.enableAutoLogin` only with a good reason. [YII ⚠]
- Harden cookies: `'identityCookie' => ['name' => '_identity', 'httpOnly' => true, 'secure' => true, 'sameSite' => \yii\web\Cookie::SAME_SITE_LAX]`; session cookie params via `session` component `'cookieParams' => ['httponly' => true, 'secure' => true, 'samesite' => 'Lax']`. Behind TLS-terminating proxies make sure Yii sees HTTPS (trusted proxy headers) or `secure` cookies may never be set. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/runtime-sessions-cookies [OPINION on values]
- Regenerate the session id on login (done by `User::login()`); logout destroys it. [YII ⚠]
- API stateless: `'enableSession' => false`. [YII ⚠]

## 4. Authorization
### AccessControl and VerbFilter
```php
'access' => ['class' => AccessControl::class, 'only' => ['create','update','delete'],
    'rules' => [['allow' => true, 'actions' => ['create','update'], 'roles' => ['@']],
                ['allow' => true, 'actions' => ['delete'], 'roles' => ['admin']]]],
'verbs'  => ['class' => VerbFilter::class, 'actions' => ['delete' => ['POST', 'DELETE']]],
```
Rules are evaluated in order; unmatched requests are denied by `AccessControl` once rules exist, but state `deny` explicitly for sensitive scopes. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-authorization (confirm default deny in `AccessControl.php` for the installed version).
`VerbFilter` answers 405; it does not authorize. [YII ⚠]

### RBAC
- Component: `'authManager' => ['class' => \yii\rbac\DbManager::class]` (tables via `php yii migrate --migrationPath=@yii/rbac/migrations`) or `PhpManager` (files). Prefer `DbManager` for multi-instance/Docker deployments, since `PhpManager` writes files into `@app/rbac`. [YII ⚠] [OPINION on preference]
- Define permissions and roles in a console init command or migration; assign roles via `$auth->assign($role, $userId)`.
- Check with `Yii::$app->user->can('updatePost', ['post' => $post])`; ownership logic in a `yii\rbac\Rule`. [YII ⚠]
- Enforce in controllers/`checkAccess()`, and also in service code that can be reached from elsewhere (console, queue). [OPINION]

## 5. CSRF and XSS
- CSRF validation is enabled by default for web requests (`request.enableCsrfValidation = true`); forms rendered with `ActiveForm`/`Html::beginForm()` include the token. For AJAX send the token from `yii.getCsrfToken()` / `X-CSRF-Token`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-best-practices
- Disabling CSRF is acceptable only for routes that never authenticate via cookies (stateless bearer-token API). Scope it (separate app/module or request component) instead of turning it off app-wide. [OPINION]
- State-changing actions use POST/PUT/PATCH/DELETE, never GET. [YII ⚠] (best practices)
- XSS: encode on output (`Html::encode`), contextually for JS/URL; use `HtmlPurifier::process()` for user HTML. Set a Content-Security-Policy header at the proxy or with a filter. [YII ⚠] [OPINION on CSP]

## 6. API token lifecycle
`HttpBearerAuth` reads `Authorization: Bearer <token>` and calls `findIdentityByAccessToken()`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-authentication
Recommended lifecycle [OPINION]:
1. Issue: `generateRandomString(40+)` or JWT from a vetted library; return the token once.
2. Store only a hash (e.g. SHA-256) of opaque tokens plus `expires_at`, `revoked_at`, `last_used_at`, `user_id`, scopes.
3. Look up by hash, check expiry/revocation/user-active in `findIdentityByAccessToken()`.
4. Rotate refresh tokens on use; revoke on logout, password change, role change.
5. Rate-limit auth endpoints (see `yii2-api`, rate limiting verified).
6. If JWT is required, add a library only after user approval and version-check its PHP 8.3 support.
Yii's built-in auth methods: `HttpBasicAuth`, `HttpBearerAuth`, `QueryParamAuth` (avoid: token in URL gets logged), `CompositeAuth`. [YII ⚠]

## 7. CORS
```php
$behaviors['corsFilter'] = [
    'class' => \yii\filters\Cors::class,
    'cors' => [
        'Origin' => array_filter(explode(',', (string) getenv('CORS_ORIGINS'))),
        'Access-Control-Request-Method' => ['GET','POST','PUT','PATCH','DELETE','OPTIONS'],
        'Access-Control-Request-Headers' => ['Authorization','Content-Type'],
        'Access-Control-Allow-Credentials' => false,         // true only for cookie auth with exact origins
        'Access-Control-Expose-Headers' => ['X-Pagination-Total-Count','X-Pagination-Page-Count','X-Pagination-Current-Page','X-Pagination-Per-Page'],
        'Access-Control-Max-Age' => 600,
    ],
];
// order: corsFilter BEFORE authenticator, and let OPTIONS through:
$behaviors['authenticator']['except'] = ['options'];
```
[YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-controllers (CORS section). Never combine credentials with wildcard origins. Allow only origins you operate. CORS is a browser rule, not authorization. [OPINION grounded in the CORS model]
Prefer same-origin deployment via a reverse proxy when feasible to avoid CORS entirely. [OPINION]

## 8. Secrets
- Sources: environment variables or the orchestrator's secret store; never in git, images, or logs. [OPINION]
- Required secrets: `cookieValidationKey`, DB password, token signing keys, mail credentials.
- Rotate on suspected exposure; keep `.env*` in `.gitignore`; commit only `.env.example` with placeholders.
- `Yii::$app->security->encryptByKey()/decryptByKey()` for app-level encryption of stored values; key management is the hard part. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-cryptography
