# Migrations (Yii 2.0, PostgreSQL)

Guide: https://www.yiiframework.com/doc/guide/2.0/en/db-migrations . Labels/status as in `postgresql.md`.

## Commands (run inside the app container if Dockerized)
```
php yii migrate/create create_post_table --interactive=0
php yii migrate --interactive=0
php yii migrate/down 1 --interactive=0
php yii migrate/history
```
[YII ⚠] Never run against a database you did not confirm is disposable or approved. Use `--migrationPath`/`--migrationNamespaces` as the project configures them [PROJECT].

## Rules
1. One logical change per migration; filenames `mYYMMDD_HHMMSS_description`. Never edit a migration that has been applied outside your machine; add a new one. [OPINION]
2. Implement `safeUp()` and `safeDown()` so the whole migration runs in a transaction (PG supports transactional DDL). Use `up()/down()` only when a statement cannot run in a transaction (`CREATE INDEX CONCURRENTLY`). [YII ⚠] [PG ⚠]
3. Always write a working `down`; if irreversible, `return false` and say why. [YII ⚠]
4. Keep migrations deterministic: no `NOW()` defaults computed in PHP, no dependency on ActiveRecord models (they change; use `$this->insert()` / raw SQL). [OPINION]
5. Seed data goes in seeds/fixtures, not schema migrations, unless it is required reference data. [OPINION]

## Example
```php
use yii\db\Migration;

final class m260101_000000_create_post_table extends Migration
{
    public function safeUp(): void
    {
        $this->createTable('{{%post}}', [
            'id' => $this->primaryKey(),
            'author_id' => $this->integer()->notNull(),
            'title' => $this->string(200)->notNull(),
            'attrs' => $this->json()->notNull()->defaultValue('{}'), // pgsql: verify it maps to jsonb
            'created_at' => $this->timestamp()->notNull()->defaultExpression('CURRENT_TIMESTAMP'),
        ]);
        $this->addForeignKey('fk_post_author', '{{%post}}', 'author_id', '{{%user}}', 'id', 'CASCADE', 'CASCADE');
        $this->createIndex('idx_post_author_id', '{{%post}}', 'author_id');
    }

    public function safeDown(): void
    {
        $this->dropTable('{{%post}}');
    }
}
```
[YII ⚠] `timestamp()` maps to `timestamp(0) without time zone` on pgsql; for `timestamptz` use `$this->db->getSchema()->createColumnSchemaBuilder('timestamptz')` or raw SQL. Confirm the mapping in `vendor/yiisoft/yii2/db/pgsql/QueryBuilder.php` before choosing. [PG] https://www.postgresql.org/docs/17/datatype-datetime.html

## Concurrent index (outside a transaction)
```php
public function up(): bool
{
    $this->execute('CREATE INDEX CONCURRENTLY idx_post_attrs ON {{%post}} USING GIN (attrs jsonb_path_ops)');
    return true;
}
public function down(): bool
{
    $this->execute('DROP INDEX CONCURRENTLY idx_post_attrs');
    return true;
}
```
[PG ⚠] https://www.postgresql.org/docs/17/sql-createindex.html

## Type change with cast
```php
$this->execute('ALTER TABLE {{%post}} ALTER COLUMN legacy_id TYPE integer USING legacy_id::integer');
```
[PG ⚠] https://www.postgresql.org/docs/17/sql-altertable.html

## RBAC tables
`php yii migrate --migrationPath=@yii/rbac/migrations` creates `auth_*` tables for `DbManager`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-authorization (see `yii2-security`).

## Verification checklist
- `migrate` then `migrate/down` then `migrate` on a disposable PG 17 DB.
- Inspect resulting DDL with `\d table` in `psql`.
- Report if you could not run a database.
