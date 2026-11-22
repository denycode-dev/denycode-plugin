# Configuration and dependency injection

Labels/status as in `architecture.md` (✔ opened, ⚠ recalled; confirm in `vendor/yiisoft/yii2`).

## Configuration
- Web entry reads `config/web.php`, console reads `config/console.php`; shared values often in `config/params.php`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/concept-configurations [PROJECT layout varies]
- `components`: `db`, `cache`, `user`, `request`, `urlManager`, `log`, `authManager`. Access via `Yii::$app->name`; components are created lazily. [YII ⚠]
- `request.cookieValidationKey` is required for web apps using cookie validation/CSRF; load it from the environment, never a literal in git. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/security-best-practices [OPINION on env source]
- Read environment with `getenv('NAME') ?: 'default'`, or the project's existing dotenv loader. Do not add `vlucas/phpdotenv` without approval. [PHP + OPINION]
- `YII_DEBUG` and `YII_ENV` are defined in the entry scripts (`web/index.php`, `yii`); production must use `false` / `prod`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/tutorial-performance-tuning

## Dependency injection
- Container: `Yii::$container` (`yii\di\Container`); `set()` for transient definitions, `setSingleton()` for shared instances. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/concept-di-container
- Constructor type-hints are auto-resolved when objects are created through `Yii::createObject()` (controllers, widgets, behaviors configured by class arrays). [YII ⚠]
- Application config can carry a `container` key with `definitions` and `singletons` in recent 2.0.x. Verify first: `grep -n "container" vendor/yiisoft/yii2/base/Application.php`. [YII ⚠]
- Locator vs DI: use `Yii::$app->get()` for framework components, constructor DI for your own services. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/concept-service-locator [OPINION on split]

Example (verify against the installed version before use):
```php
final class OrderController extends \yii\web\Controller
{
    public function __construct($id, $module, private OrderService $orders, $config = [])
    {
        parent::__construct($id, $module, $config);
    }
}
// config/web.php
'container' => ['singletons' => [OrderService::class => OrderService::class]],
```
Promoted constructor properties need PHP 8.0+; fine on 8.3, but check `composer.json` `require.php`. [PHP]

## Pitfalls
- Circular constructor dependencies fail at resolution time.
- Singletons live for one request under PHP-FPM but across requests under long-running workers (RoadRunner/Swoole); never store per-request data in them. [OPINION]
