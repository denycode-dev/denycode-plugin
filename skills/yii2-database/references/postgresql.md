# PostgreSQL 17 with Yii 2.0

Labels: **[YII]**, **[PHP]**, **[PG]**, **[PROJECT]**, **[OPINION]**. Status: ✔ page opened while authoring, ⚠ recalled (confirm in `vendor/yiisoft/yii2/db/pgsql/` and the PG docs before relying). PG doc URLs below were not fetched in this authoring session; run `.agents/tools/validate-skills.py --check-urls` with network access.

## Contents
1. Connection
2. PDO driver
3. Transactions
4. Identity columns and sequences
5. JSON and JSONB
6. Indexes
7. Case sensitivity
8. Parameter binding
9. Migration limitations
10. Version note

## 1. Connection
```php
// config/db.php, values from environment [OPINION]
return [
    'class' => \yii\db\Connection::class,
    'dsn' => sprintf('pgsql:host=%s;port=%s;dbname=%s', getenv('DB_HOST') ?: 'db', getenv('DB_PORT') ?: '5432', getenv('DB_NAME')),
    'username' => getenv('DB_USER'),
    'password' => getenv('DB_PASSWORD'),
    'charset' => 'utf8',
    // production: 'enableSchemaCache' => true, 'schemaCacheDuration' => 3600,
];
```
- DSN prefix `pgsql:` selects `yii\db\pgsql\Schema` / `QueryBuilder`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/db-dao
- Host is the Compose service name inside Docker, not `localhost`. [PROJECT] (see `yii2-docker`)
- PostgreSQL's client encoding follows the database; `charset` only issues `SET NAMES`. Create the database as UTF8. [PG ⚠] https://www.postgresql.org/docs/17/multibyte.html
- Schema search path: for non-`public` schemas set `'schemaMap' => ['pgsql' => ['class' => \yii\db\pgsql\Schema::class, 'defaultSchema' => 'app']]`. [YII ⚠]

## 2. PDO PostgreSQL driver
- Requires PHP extension `pdo_pgsql`. Check: `php -m | grep -i pdo_pgsql`. [PHP] https://www.php.net/manual/en/ref.pdo-pgsql.php
- The official `yiisoftware/yii2-php` images are documented as bundling extensions needed by Yii 2; do not assume `pdo_pgsql` is present, verify it. [PROJECT ✔ https://github.com/yiisoft/yii2-docker]

## 3. Transactions
- PostgreSQL DDL is transactional, so a failed migration step can roll back cleanly: use `safeUp()/safeDown()` (Yii wraps them in a transaction). [PG ⚠] https://www.postgresql.org/docs/17/transaction-iso.html [YII ⚠ db-migrations]
- Default isolation is READ COMMITTED; pass `Transaction::SERIALIZABLE` or `REPEATABLE READ` to `beginTransaction()` when needed and be ready to retry on SQLSTATE `40001`. [PG ⚠] [YII ⚠]
- After an error inside a transaction PostgreSQL marks it aborted; every later statement fails until rollback. Do not catch-and-continue inside `transaction()`. [PG ⚠]

## 4. Identity columns and sequences
- `$this->primaryKey()` in a migration maps to `serial`; `bigPrimaryKey()` to `bigserial` on pgsql. [YII ⚠] (confirm type map in `vendor/yiisoft/yii2/db/pgsql/QueryBuilder.php`)
- SQL-standard identity (`GENERATED ALWAYS|BY DEFAULT AS IDENTITY`) is not produced by the schema builder; use `$this->execute('CREATE TABLE ...')` or `ALTER TABLE ... ADD GENERATED ...`. [PG ⚠] https://www.postgresql.org/docs/17/sql-createtable.html
- Inserting explicit ids (fixtures, imports) does not advance the sequence. After such imports run `SELECT setval(pg_get_serial_sequence('table','id'), COALESCE(MAX(id),1)) FROM table`. [PG ⚠] https://www.postgresql.org/docs/17/functions-sequence.html
- Yii's pgsql `insert()` reads the new primary key via `RETURNING` (recollection of `yii\db\pgsql\Schema::insert`); verify with `grep -n RETURNING vendor/yiisoft/yii2/db/pgsql/*.php`. [YII ⚠]

## 5. JSON and JSONB
- Prefer `jsonb` for queryable documents (binary, indexable); `json` preserves text/ordering. [PG ⚠] https://www.postgresql.org/docs/17/datatype-json.html
- Migration column: use `$this->json()`; on pgsql the abstract JSON type is recalled to map to `jsonb`. There is no `jsonb()` builder method to rely on. Confirm with `grep -n "TYPE_JSON" vendor/yiisoft/yii2/db/pgsql/QueryBuilder.php`, and use `$this->execute()` with explicit `jsonb` if it maps to `json`. [YII ⚠]
- Write via `yii\db\JsonExpression` when the column is not auto-detected; query with `['@>', 'attrs', new JsonExpression([...])]` or raw `attrs @> :v::jsonb` with a bound JSON string. [YII ⚠ + PG ⚠]
- Reading `jsonb` columns returns decoded PHP arrays through the pgsql `ColumnSchema`. Mutating a nested array in place may not mark the attribute dirty; reassign the whole attribute. [YII ⚠] [OPINION on pattern]
- Index with GIN via raw SQL: `CREATE INDEX idx_x_attrs ON x USING GIN (attrs jsonb_path_ops)`. [PG ⚠] https://www.postgresql.org/docs/17/gin.html

## 6. Indexes
- `createIndex($name, $table, $columns, $unique)` creates B-tree only; use `execute()` for GIN/GiST/BRIN, partial, expression, `INCLUDE`, or `CONCURRENTLY`. [YII ⚠] [PG ⚠] https://www.postgresql.org/docs/17/sql-createindex.html
- `CREATE INDEX CONCURRENTLY` cannot run inside a transaction: use `up()` (not `safeUp()`) for it. [PG ⚠]
- PostgreSQL does not index foreign-key columns automatically; add an index on the referencing column. [PG ⚠] https://www.postgresql.org/docs/17/ddl-constraints.html

## 7. Case sensitivity
- Unquoted identifiers fold to lowercase; Yii quotes with `"..."`, so a column created as `userId` must always be quoted and is distinct from `userid`. Use snake_case. [PG ⚠] https://www.postgresql.org/docs/17/sql-syntax-lexical.html
- String comparison and `LIKE` are case-sensitive in PostgreSQL. Yii's `['like', ...]` condition emits `ILIKE` on pgsql (confirm via `grep -rn ILIKE vendor/yiisoft/yii2/db/pgsql/`). For equality ignoring case use `citext` (extension) or `lower(col) = lower(:v)` with a matching expression index. [YII ⚠] [PG ⚠] https://www.postgresql.org/docs/17/citext.html
- Unique emails: `CREATE UNIQUE INDEX ... ON users (lower(email))`; validate with a case-insensitive check, rely on the index for the race. [OPINION]

## 8. Parameter binding
- Bind with `:name` and `['name' => $v]`; Yii uses PDO prepared statements and infers PDO types. Booleans bind as booleans. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/db-dao
- Placeholders cannot stand in for identifiers, `ORDER BY` direction, or `LIMIT` expressions built as SQL text; allowlist those. [PG/PDO ⚠] [OPINION on allowlist]
- Casts like `:v::jsonb` are valid in PG, but `::` right after a PDO placeholder can confuse some drivers; if it fails use `CAST(:v AS jsonb)`. [PHP/PDO ⚠] verify on the project's PHP.
- A literal `?` in JSONB operators (`?`, `?|`, `?&`) collides with PDO positional placeholders; use `jsonb_exists()` / `jsonb_exists_any()` functions instead. [PHP/PDO + PG ⚠] https://www.postgresql.org/docs/17/functions-json.html

## 9. Migration limitations on PostgreSQL
- `ALTER COLUMN ... TYPE` often needs `USING col::newtype`; `$this->alterColumn()` does not add it unless you write the type as `integer USING col::integer`. [YII ⚠] [PG ⚠] https://www.postgresql.org/docs/17/sql-altertable.html
- `renameColumn`, `addForeignKey`, `dropForeignKey` work; enum types need `CREATE TYPE` via `execute()`, and adding enum values cannot be rolled back; prefer `CHECK` constraints or lookup tables for evolving sets. [PG ⚠] [OPINION]
- No `AFTER column` positioning, no `ENGINE`, no `UNSIGNED`. Keep money as `numeric(p,s)`, never float. [PG ⚠]

## 10. Version note
Project target is PostgreSQL 17 and PHP 8.3. Official Yii release-cycle page lists PHP 7.3 to 8.4 for 2.0.50+ while the 2.0.54 announcement mentions PHP 8.5 support, so PHP 8.3 is inside both ranges. [YII ✔] https://www.yiiframework.com/release-cycle https://www.yiiframework.com/news/748/yii-2-0-54 PostgreSQL 17 compatibility of every Yii pgsql code path is **not** proven by this document; run the project's DB tests against a PG 17 container.
