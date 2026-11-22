# Yii2 performance reference

Labels: [YII] [PHP] [PG] [OPINION]. Status: ✔ opened, ⚠ recalled; confirm in vendor source.

## Contents
1. Detect N+1
2. Query shaping and batching
3. PostgreSQL indexes and EXPLAIN
4. Caching
5. HTTP caching
6. Pagination at scale
7. Memory
8. Profiling and debug toolbar
9. Production checklist

## 1. Detect N+1
- Debug toolbar DB panel shows duplicated similar queries. [YII ⚠] https://www.yiiframework.com/extension/yiisoft/yii2-debug/doc/guide
- In tests, count queries: enable `Yii::getLogger()` profiling or use `Yii::$app->db->enableLogging/enableProfiling` and assert the count after the action. [YII ⚠] [OPINION on pattern]
- Fix: `Post::find()->with('author', 'tags')->all()`; for nested use `'comments.user'`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/db-active-record

## 2. Query shaping and batching
- `->select(['id','title'])`, `->asArray()` for DTO-like reads, `->limit()`, `->indexBy('id')`.
- Large sets: `->batch(1000)` / `->each(1000)`; keep per-batch work small. [YII ⚠]
- Aggregates in SQL (`COUNT`, `SUM`, `GROUP BY`), not in PHP loops.
- Avoid `joinWith()` with `hasMany` and pagination together without understanding duplicate rows/limit semantics; prefer two queries. [YII ⚠] [OPINION]

## 3. PostgreSQL indexes and EXPLAIN
- `EXPLAIN (ANALYZE, BUFFERS) SELECT ...` shows actual times and buffer hits (executes the query; wrap writes in a rolled-back transaction). [PG ⚠] https://www.postgresql.org/docs/17/sql-explain.html https://www.postgresql.org/docs/17/using-explain.html
- Composite index order follows equality predicates first then range/sort: `(tenant_id, status, created_at)`. [PG ⚠] https://www.postgresql.org/docs/17/indexes-multicolumn.html
- Partial index for hot subsets: `CREATE INDEX ... ON post (created_at) WHERE status = 'published'`. [PG ⚠] https://www.postgresql.org/docs/17/indexes-partial.html
- Index FK columns manually (not automatic). GIN for `jsonb @>` and full text. [PG ⚠] https://www.postgresql.org/docs/17/gin.html
- Create on large live tables with `CONCURRENTLY` (outside a transaction, so `up()` not `safeUp()`). See `yii2-database/references/migrations.md`.
- `pg_stat_statements` identifies slow queries but must be enabled in server config and the extension created. [PG ⚠] https://www.postgresql.org/docs/17/pgstatstatements.html
- Run `ANALYZE` after bulk loads before judging plans. [PG ⚠]

## 4. Caching
```php
$data = Yii::$app->cache->getOrSet(['dashboard', $userId, $locale], function () use ($userId) {
    return $this->buildDashboard($userId);
}, 300, new \yii\caching\TagDependency(['tags' => ["user-$userId"]]));
// invalidate: \yii\caching\TagDependency::invalidate(Yii::$app->cache, "user-$userId");
```
- `getOrSet()`, dependencies (`TagDependency`, `DbDependency`, `FileDependency`) exist in 2.0.x. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/caching-data
- Schema cache: on `Connection` set `enableSchemaCache => true` and a `schemaCacheDuration`; flush after migrations with `php yii cache/flush-schema`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/tutorial-performance-tuning
- Query cache: `Yii::$app->db->cache(fn ($db) => ..., $duration)`; useful for rarely changing reference data. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/caching-data
- Cache backends: `FileCache` (single node, dev), `DbCache`, Redis via `yiisoft/yii2-redis` (only if already installed or approved). Multi-container deployments need a shared backend. [YII ⚠] [OPINION]
- Include every varying input (user, locale, tenant, query params) in the key.

## 5. HTTP caching
```php
'httpCache' => [
    'class' => \yii\filters\HttpCache::class,
    'only' => ['index'],
    'lastModified' => fn ($action, $params) => Post::find()->max('updated_at_ts'),
    'etagSeed' => fn ($action, $params) => serialize([Post::find()->count(), Post::find()->max('updated_at_ts')]),
],
```
[YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/caching-http . Do not use on responses that vary by user without proper `Cache-Control: private`/`Vary`. [OPINION]

## 6. Pagination at scale
- Bound `pageSizeLimit`. Avoid unbounded `totalCount` queries on very large tables (use `'totalCount' => $estimate` or keyset pagination for feeds). [YII ⚠] [OPINION]
- Deep `OFFSET` is O(offset); keyset (`WHERE (created_at, id) < (:c, :i) ORDER BY created_at DESC, id DESC LIMIT n`) scales. [PG ⚠] https://www.postgresql.org/docs/17/queries-limit.html

## 7. Memory
- Use `batch()/each()`, `asArray()`, unset large variables in loops, avoid building giant arrays for JSON; stream or paginate exports.
- PHP `memory_limit` is a guardrail, not a fix. [PHP] https://www.php.net/manual/en/ini.core.php

## 8. Profiling and debug toolbar
- `yiisoft/yii2-debug` is a dev dependency (template pins `~2.1.0`); enable only when `YII_ENV_DEV`, restrict `allowedIPs`, never in production. [✔ version pin via Packagist https://packagist.org/packages/yiisoft/yii2-app-basic] [YII ⚠ rest]
- Manual profiling: `Yii::beginProfile('x', __METHOD__)` / `Yii::endProfile('x', __METHOD__)`. [YII ⚠]

## 9. Production checklist
- [ ] `YII_DEBUG=false`, `YII_ENV=prod`; Gii and debug modules off [YII ⚠]
- [ ] `composer install --no-dev --optimize-autoloader` (add `--classmap-authoritative` only if you understand the tradeoff) [YII ⚠ perf guide] [Composer docs]
- [ ] OPcache enabled and sized; `opcache.validate_timestamps=0` only with deploy-time reset [PHP ⚠] https://www.php.net/manual/en/opcache.configuration.php
- [ ] Schema cache enabled; flushed on deploy
- [ ] Cache backend shared across instances
- [ ] Assets published/bundled; static files served by the web server/CDN, not PHP
- [ ] Logs at `warning+`, rotated; no profiling targets in prod
- [ ] Slow-query logging or `pg_stat_statements` available
- [ ] Indexes match top queries (EXPLAIN evidence)
- [ ] List endpoints paginated and bounded
