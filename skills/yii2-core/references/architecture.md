# Yii2 architecture and layering

Labels: **[YII]** official Yii 2.0 guide/API, **[PHP]**, **[PROJECT]** confirm by audit, **[OPINION]** recommendation, not a Yii rule.
Status: ✔ = page opened while authoring; ⚠ = recalled knowledge, confirm in `vendor/yiisoft/yii2` before relying.

## Contents
1. Where code belongs
2. Controllers and actions
3. Models and scenarios
4. Views and layouts
5. Modules
6. Behaviors and events
7. Template detection

## 1. Where code belongs
| Concern | Place | Label |
|---|---|---|
| HTTP input/output, filters, redirects | Controller | [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-controllers |
| Data shape, validation, scenarios | Model (`yii\base\Model` / ActiveRecord) | [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-models |
| Cross-cutting model behavior (timestamps, blame) | Behavior | [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/concept-behaviors |
| Multi-step business operation | Plain service class injected into controller | [OPINION] |
| Global singletons (db, cache, user) | Application component | [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-application-components |
| Feature slice with own controllers/views | Module | [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-modules |

## 2. Controllers and actions
- Extend `yii\web\Controller` (web) or `yii\rest\Controller` / `ActiveController` (API, see `yii2-api`). [YII ⚠]
- `OrderItemController` maps to route segment `order-item`; `actionViewDetail()` maps to `view-detail`. [YII ⚠]
- Declare filters in `behaviors()`; always merge parent behaviors:
```php
public function behaviors(): array
{
    return array_merge(parent::behaviors(), [
        'verbs' => ['class' => \yii\filters\VerbFilter::class, 'actions' => ['delete' => ['POST']]],
        'access' => ['class' => \yii\filters\AccessControl::class, 'rules' => [['allow' => true, 'roles' => ['@']]]],
    ]);
}
```
- Constructor injection in a controller keeps the `($id, $module, ..., $config = [])` signature and calls `parent::__construct($id, $module, $config)`. [YII ⚠ concept-di-container]

## 3. Models and scenarios
- `rules()` declares validation and which attributes are *safe* for massive assignment; `scenarios()` customizes per context. Attributes covered by no rule are not safe. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-models
- Use `$model->load($data)` then `$model->validate()` or `$model->save()`. For JSON bodies use `load($data, '')`. [YII ⚠]
- Keep form/input models (`yii\base\Model`) separate from ActiveRecord when the input shape differs from the table. [OPINION]

## 4. Views and layouts
- Render with `$this->render('view', [...])`; layouts live in `views/layouts`. Encode output with `\yii\helpers\Html::encode()`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/structure-views
- Prefer `Html::a()` and `Url::to()` over string concatenation. [OPINION]

## 5. Modules
- `class XModule extends \yii\base\Module`, registered under `modules` in config; controllers resolve via `controllerNamespace`. Use for versioned APIs (`modules/v1`) or separable features. [YII ⚠]
- Do not create a module for a single controller. [OPINION]

## 6. Behaviors and events
- Attach behaviors in `behaviors()`; common core ones: `TimestampBehavior`, `BlameableBehavior`, `SluggableBehavior`. [YII ⚠]
- `TimestampBehavior` writes UNIX integer timestamps by default; for PostgreSQL `timestamptz` columns set `value => new \yii\db\Expression('NOW()')`. [YII ⚠ + PG]
- Events: `$obj->on(Foo::EVENT_X, $handler)`; fire with `$this->trigger(self::EVENT_X, new Event())`. Prefer explicit method calls for core business flow; events fit extension points. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/concept-events [OPINION on preference]

## 7. Template detection
- Basic template: top-level `controllers/ models/ views/ config/ web/`.
- Advanced template: `frontend/ backend/ common/ console/` with `environments/` and `init`.
- Anything else: custom; record what you found in the audit. [PROJECT]
