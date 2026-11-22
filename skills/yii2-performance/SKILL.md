---
name: yii2-performance
description: Yii Framework 2.0 performance guidance for query optimization, N+1 detection, eager loading, PostgreSQL indexing and EXPLAIN, data and HTTP caching, schema cache, pagination, memory use, profiling with the Yii debug toolbar and a production performance checklist. Targets Yii 2.0.x only. Use this skill whenever a Yii2 page or API endpoint is slow, queries multiply, memory grows, caching is requested, or before a production release, even if the user only says "make it faster" or "why so many queries".
---

# Yii2 Performance

Target: **Yii 2.0.x** on PHP 8.3 and PostgreSQL 17. Measure first, change second, measure again.

## When to activate
Slow endpoints, high query counts, memory or timeout issues, caching design, index design, pre-release hardening. Do NOT activate for general feature work.

## Workflow
1. **Reproduce and measure**: note baseline (response time, query count, memory) using the Yii debug toolbar (dev only) or logs; for PostgreSQL use `EXPLAIN (ANALYZE, BUFFERS)` on realistic data.
2. **Find the dominant cost** (queries, N+1, large payloads, missing indexes, serialization, external calls).
3. **Fix in this order**: query count (eager loading) → query shape (select columns, filters, pagination) → indexes → caching → infrastructure.
4. **Re-measure** and record before/after; keep changes that earn it.
5. **Guard** the fix with a test (query-count assertion or contract test) where practical (`yii2-testing`).
6. **Report** findings, numbers, and what you could not measure.

## Coding standards
- Never optimize without a measurement or a clear complexity bug (N+1).
- Eager load with `with()`; `asArray()` for read-only lists; `batch()/each()` for large sets; `select()` narrow columns (`references/performance.md`).
- Always paginate list endpoints; bound `per-page`.
- Cache only data whose invalidation you can explain; set dependencies/TTL; key by every varying input.
- Add indexes via migrations matched to real predicates/orderings; verify with `EXPLAIN`.

## Common mistakes
- Caching before fixing N+1; caching per-user data under a shared key (data leak).
- Leaving `YII_DEBUG`/debug toolbar/Gii enabled in production.
- Indexing every column; or an index not matching the `WHERE` + `ORDER BY` order.
- `COUNT(*)` on huge tables on every page view; deep `OFFSET` pagination.
- Loading entire result sets into memory with `->all()` in console/queue code.
- Forgetting PostgreSQL planner statistics (`ANALYZE`) on freshly loaded data when comparing plans.

## Security considerations
Cached responses must not cross users/tenants; do not cache authorization decisions longer than permission changes matter; profiler/debug output exposes SQL and config, so keep it off in production and restricted by IP in dev.

## Verification requirements
Report measured numbers with method and environment. If no DB/profiler is available, say the finding is from static analysis only.

## Official documentation
- Performance tuning: https://www.yiiframework.com/doc/guide/2.0/en/tutorial-performance-tuning
- Caching overview: https://www.yiiframework.com/doc/guide/2.0/en/caching-overview
- Data caching: https://www.yiiframework.com/doc/guide/2.0/en/caching-data
- HTTP caching: https://www.yiiframework.com/doc/guide/2.0/en/caching-http
- Pagination: https://www.yiiframework.com/doc/guide/2.0/en/output-pagination
- Debug toolbar: https://www.yiiframework.com/extension/yiisoft/yii2-debug/doc/guide
- PostgreSQL EXPLAIN: https://www.postgresql.org/docs/17/sql-explain.html

## References
- [Queries, caching, profiling, production checklist](references/performance.md)
