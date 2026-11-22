---
name: yii2-database
description: Yii Framework 2.0 database guidance for DAO, Query Builder, ActiveRecord, ActiveQuery, relations, eager loading, transactions, migrations, indexes, constraints and safe parameter binding, with PostgreSQL 17 specifics (identity and serial keys, JSONB, case sensitivity, transactional DDL). Targets Yii 2.0.x only. Use this skill whenever writing or changing a Yii2 ActiveRecord model, query, relation, migration, transaction, schema or SQL, or diagnosing slow or wrong queries, even if the user only says "add a table", "add a column", "fetch these records" or "why is this query slow".
---

# Yii2 Database (PostgreSQL-first)

Target: **Yii 2.0.x**, PostgreSQL 17 via PDO `pgsql`. Do not write MySQL syntax (backticks, `AUTO_INCREMENT`, `ENGINE=`, `LIMIT x,y`) and do not assume MySQL behavior.

## When to activate
Models backed by tables, queries, relations, migrations, transactions, indexes, constraints, DB config. Do NOT activate for REST wiring (`yii2-api`), input rules (`yii2-validation`, though DB constraints are shared), or Compose networking (`yii2-docker`).

## Workflow
1. **Inspect**: `config/db.php` (and test DB config), `migrations/` naming, existing models' `tableName()`, current schema if reachable. Check the DB driver in the DSN (`pgsql:`). Do not run migrations against any database you did not confirm is a dev/test database.
2. **Choose the tool**:
   - ActiveRecord: domain CRUD, relations, model validation. 
   - Query Builder / `Query`: dynamic reads, reports, joins, aggregates.
   - DAO `createCommand($sql, $params)`: PostgreSQL-specific SQL (CTEs, window functions, `ON CONFLICT`, JSONB operators) with bound parameters.
3. **Write migrations for every schema change** (`references/migrations.md`); never alter schema by hand or through the model.
4. **Wrap multi-step writes in a transaction.**
5. **Check query count and plan** for lists and relations (eager loading; `EXPLAIN (ANALYZE, BUFFERS)` on dev data; see `yii2-performance`).
6. **Verify**: run the migration up and down on a disposable database, run model/functional tests, report anything not executed.

## Coding standards
- Table and column names snake_case, lowercase (`user_id`), so PostgreSQL never needs quoted identifiers. [OPINION grounded in PG folding rule]
- Use `{{%table}}` and `[[column]]` quoting in raw SQL; bind all values: `:id` + `['id' => $id]`. Never concatenate request data into SQL, including `ORDER BY` columns and `LIMIT` (allowlist them).
- Prefer hash-format `where(['status' => $s])`; string-format `where('a = :a', [':a' => $a])` only with bound params.
- `select()` only needed columns for lists; `->asArray()` for read-only large reads; `->batch()` / `->each()` for big sets.
- Eager load relations with `with()`; use `joinWith()` only when filtering/sorting by the relation (it adds a JOIN).
- Define DB-level constraints (NOT NULL, UNIQUE, FK, CHECK) in migrations and mirror them in model rules.
- Multi-step operations: `Yii::$app->db->transaction(function ($db) { ... })`.

## Common mistakes
- MySQL-isms in migrations or raw SQL (`tinyint(1)`, backticks, `ON DUPLICATE KEY UPDATE`).
- camelCase column names that force quoting.
- N+1: looping over `$model->relation` without `with()`.
- Running `CREATE INDEX CONCURRENTLY` inside `safeUp()` (it cannot run inside a transaction block).
- `like` with unescaped user input expecting exact match; case sensitivity surprises (see `references/postgresql.md`).
- Catching `Exception` around `save()` and swallowing the failure; `save()` returns `false` on validation failure, check it.
- Relying only on a `unique` validator; a race still needs a UNIQUE constraint plus handling `yii\db\IntegrityException`.

## Security considerations
Parameterize everything; allowlist dynamic identifiers; apply least-privilege DB roles (app role without superuser, separate migration role where practical); never log bound secrets; do not expose PostgreSQL ports (see `yii2-docker`).

## Verification requirements
- `php -l` changed files; run the migration `up` then `down` on a disposable DB; run existing tests for touched models.
- Confirm any Yii DB API you use in `vendor/yiisoft/yii2/db/` (and `db/pgsql/`).
- Report PG behaviors you could not test; do not infer from MySQL experience.

## Official documentation
- DAO: https://www.yiiframework.com/doc/guide/2.0/en/db-dao
- Query Builder: https://www.yiiframework.com/doc/guide/2.0/en/db-query-builder
- ActiveRecord: https://www.yiiframework.com/doc/guide/2.0/en/db-active-record
- Migrations: https://www.yiiframework.com/doc/guide/2.0/en/db-migrations
- Working with databases (tutorial): https://www.yiiframework.com/doc/guide/2.0/en/start-databases
- PostgreSQL 17 docs: https://www.postgresql.org/docs/17/

## References
- [PostgreSQL specifics](references/postgresql.md)
- [ActiveRecord, DAO and query patterns](references/activerecord-dao.md)
- [Migrations](references/migrations.md)
