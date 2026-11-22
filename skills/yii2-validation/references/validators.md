# Yii2 validators, scenarios and patterns

Labels: [YII] [PHP] [PG] [OPINION]. Status: ✔ opened, ⚠ recalled; confirm in `vendor/yiisoft/yii2/validators/` and `base/Model.php`.
Guide: https://www.yiiframework.com/doc/guide/2.0/en/input-validation ; https://www.yiiframework.com/doc/guide/2.0/en/tutorial-core-validators

## Core validators (names usable in rules) [YII ⚠]
`required`, `string`, `integer`, `number`, `boolean`, `email`, `url`, `date`, `datetime`/`time` (via DateValidator), `in`, `compare`, `match`, `each`, `exist`, `unique`, `filter`, `default`, `trim`, `ip`, `file`, `image`, `safe`, `double`, `captcha`. List the set actually installed with `ls vendor/yiisoft/yii2/validators/` (and `captcha/`).

## Rules example
```php
public function rules(): array
{
    return [
        [['email', 'name'], 'trim'],
        [['email', 'name', 'password'], 'required', 'on' => self::SCENARIO_CREATE],
        ['email', 'email'],
        ['email', 'string', 'max' => 254],
        ['email', 'unique', 'targetClass' => User::class, 'targetAttribute' => 'email',
            'filter' => fn ($q) => $this->isNewRecord ? $q : $q->andWhere(['<>', 'id', $this->id])],
        ['age', 'integer', 'min' => 0, 'max' => 150],
        ['active', 'boolean'],
        ['tags', 'each', 'rule' => ['string', 'max' => 30]],
        ['tags', 'validateTagCount'],
    ];
}

public function validateTagCount(string $attribute, ?array $params, \yii\validators\InlineValidator $validator): void
{
    if (is_array($this->$attribute) && count($this->$attribute) > 10) {
        $this->addError($attribute, 'At most 10 tags are allowed.');
    }
}
```
- Inline validator signature `($attribute, $params, $validator)`. [YII ⚠]
- `filter` option on `unique`/`exist` takes a callable receiving the query (confirm in `ExistValidator.php`). [YII ⚠]
- On PostgreSQL `unique` is case-sensitive unless the column is `citext` or you compare with `lower()`; add a `lower(email)` UNIQUE index too. [PG ⚠] https://www.postgresql.org/docs/17/citext.html

## Custom class validator
```php
final class SlugValidator extends \yii\validators\Validator
{
    public $message = '{attribute} may contain lowercase letters, digits and dashes only.';

    public function validateAttribute($model, $attribute): void
    {
        if (!preg_match('/^[a-z0-9]+(?:-[a-z0-9]+)*$/', (string) $model->$attribute)) {
            $this->addError($model, $attribute, $this->message);
        }
    }
}
// rules: ['slug', SlugValidator::class]
```
[YII ⚠] Class-based validators are reusable and unit-testable; inline ones are fine for one-off rules. [OPINION]

## Scenarios and safe attributes
```php
public const SCENARIO_CREATE = 'create';
public const SCENARIO_UPDATE = 'update';

public function scenarios(): array
{
    $s = parent::scenarios();
    $s[self::SCENARIO_CREATE] = ['email', 'name', 'password'];
    $s[self::SCENARIO_UPDATE] = ['name', '!role'];   // '!' = validated but NOT safe for massive assignment
    return $s;
}
```
- An attribute is safe if it appears in the active scenario without `!` prefix; with `scenarios()` not overridden, attributes in `rules()` for that scenario are safe. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-models
- Privileged fields (`role`, `owner_id`, `status`) must be set in code, not from request data. [OPINION]
- `$model->setScenario()` before `load()`.

## Form models for APIs
```php
final class CreatePostForm extends \yii\base\Model
{
    public $title; public $body;
    public function rules(): array { return [[['title','body'], 'required'], ['title','string','max'=>200]]; }
}
$form = new CreatePostForm();
if ($form->load(\Yii::$app->request->getBodyParams(), '') && $form->validate()) { /* map to AR */ }
return $form;  // rest Serializer returns 422 with errors when hasErrors()
```
[YII ⚠]

## Query-parameter validation
Use a search/filter `Model` for `sort`, `page`, `q`, `status`: declare `in` rules for enums, `integer` with `min/max` for paging, then build the query only from validated values. [OPINION]

## Error messages
- Use `message`, `tooLong`, `tooShort`, `wrongType` options per rule; attribute labels from `attributeLabels()`. [YII ⚠]
- Keep API error keys equal to the JSON field names the client sends (see `yii2-react-integration`). [OPINION]

## Database constraint pairing
| Rule | Constraint |
|---|---|
| `required` | `NOT NULL` |
| `unique` | `UNIQUE` index (case-insensitive via `lower(...)` if needed); catch `\yii\db\IntegrityException` |
| `exist` | `FOREIGN KEY` |
| `in` / `integer min/max` | `CHECK` |
| `string max` | `varchar(n)` or `CHECK (char_length(col) <= n)` |
[PG ⚠] https://www.postgresql.org/docs/17/ddl-constraints.html
