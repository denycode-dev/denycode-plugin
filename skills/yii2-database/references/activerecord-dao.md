# ActiveRecord, ActiveQuery, Query Builder and DAO patterns

Labels/status as in `postgresql.md`. Guide pages: https://www.yiiframework.com/doc/guide/2.0/en/db-active-record , https://www.yiiframework.com/doc/guide/2.0/en/db-query-builder , https://www.yiiframework.com/doc/guide/2.0/en/db-dao

## ActiveRecord model skeleton
```php
namespace app\models;

use yii\db\ActiveRecord;

/**
 * @property int $id
 * @property string $title
 * @property int $author_id
 */
final class Post extends ActiveRecord
{
    public static function tableName(): string
    {
        return '{{%post}}';
    }

    public function rules(): array
    {
        return [
            [['title', 'author_id'], 'required'],
            ['title', 'string', 'max' => 200],
            ['author_id', 'exist', 'targetClass' => User::class, 'targetAttribute' => 'id'],
        ];
    }

    public function getAuthor(): \yii\db\ActiveQuery
    {
        return $this->hasOne(User::class, ['id' => 'author_id']);
    }
}
```
[YII ⚠] `final` and return types are PHP choices; confirm they do not conflict with Gii/extension code in the project [PROJECT].

## ActiveQuery and eager loading
```php
// N+1 (bad): one query per post
foreach (Post::find()->all() as $p) { echo $p->author->name; }

// Fixed: 2 queries
foreach (Post::find()->with('author')->all() as $p) { echo $p->author->name; }

// Filter by relation: JOIN + eager load
Post::find()->joinWith('author a')->andWhere(['a.is_active' => true])->all();
```
[YII ⚠] `with()` issues one extra query per relation; `joinWith()` adds a JOIN and eager-loads by default.

Custom query class: override `public static function find()` to return a dedicated `ActiveQuery` subclass and add named scopes (`published()`, `byAuthor($id)`). [YII ⚠] [OPINION on use]

## Query Builder
```php
$rows = (new \yii\db\Query())
    ->select(['a.id', 'count' => 'COUNT(p.id)'])
    ->from(['a' => '{{%user}}'])
    ->leftJoin(['p' => '{{%post}}'], 'p.author_id = a.id')
    ->where(['a.is_active' => true])
    ->groupBy('a.id')
    ->orderBy(['count' => SORT_DESC])
    ->limit(20)
    ->all();
```
`andFilterWhere()` skips empty values, which is useful for optional filters but means an empty string filter is ignored, not matched. [YII ⚠]

## DAO with PostgreSQL features
```php
Yii::$app->db->createCommand(
    'INSERT INTO {{%counter}} (name, hits) VALUES (:n, 1)
     ON CONFLICT (name) DO UPDATE SET hits = {{%counter}}.hits + 1',
    [':n' => $name]
)->execute();
```
`ON CONFLICT` is PostgreSQL syntax [PG] https://www.postgresql.org/docs/17/sql-insert.html . Yii also offers `Command::upsert()` (check availability: `grep -n "function upsert" vendor/yiisoft/yii2/db/Command.php`). [YII ⚠]

## Transactions
```php
Yii::$app->db->transaction(function (\yii\db\Connection $db) use ($order, $items) {
    if (!$order->save()) { throw new \RuntimeException('order'); }
    foreach ($items as $item) {
        $item->order_id = $order->id;
        if (!$item->save()) { throw new \RuntimeException('item'); }
    }
});
```
- The closure form commits on success and rolls back on any `Throwable`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/db-dao
- `ActiveRecord::transactions()` can declare per-scenario atomic operations (`OP_INSERT|OP_UPDATE|OP_DELETE|OP_ALL`). [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/db-active-record
- Use `SELECT ... FOR UPDATE` via `createCommand` (or `Query` with a `forUpdate` suffix; verify method existence in your version) for row locking; keep transactions short. [PG ⚠] https://www.postgresql.org/docs/17/explicit-locking.html

## Batch reads
```php
foreach (Post::find()->where(['status' => 'draft'])->batch(500) as $chunk) { /* ... */ }
foreach (Post::find()->each(500) as $post) { /* ... */ }
```
[YII ⚠] On pgsql batch uses a server-side-friendly approach per Yii docs; confirm memory behavior in `db-query-builder` before relying for huge sets.

## Mass assignment
Only call `$model->load()` with data that passed through rules; for ActiveRecord with extra privileged columns (`role`, `is_admin`) use scenarios or an input `Model`. See `yii2-validation`.
