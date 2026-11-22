# REST patterns for Yii 2.0

Labels: [YII] [PHP] [PG] [PROJECT] [OPINION]. Status: ✔ opened while authoring, ⚠ recalled; confirm in `vendor/yiisoft/yii2/rest/`.

## Contents
1. Application config
2. Controller
3. Resource shaping
4. Pagination, sorting, filtering
5. Rate limiting (verified)
6. Versioning
7. Custom (non-CRUD) endpoint

## 1. Application config
```php
'components' => [
    'request' => [
        'cookieValidationKey' => getenv('COOKIE_VALIDATION_KEY'), // only needed if cookies/CSRF are used
        'parsers' => ['application/json' => \yii\web\JsonParser::class],
        // stateless token API: 'enableCsrfValidation' => false  (see yii2-security before doing this)
    ],
    'response' => ['format' => \yii\web\Response::FORMAT_JSON],
    'user' => ['identityClass' => \app\models\User::class, 'enableSession' => false, 'loginUrl' => null],
    'urlManager' => [
        'enablePrettyUrl' => true, 'enableStrictParsing' => true, 'showScriptName' => false,
        'rules' => [['class' => \yii\rest\UrlRule::class, 'controller' => ['v1/post']]],
    ],
],
```
[YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-quick-start , https://www.yiiframework.com/doc/guide/2.0/en/rest-routing
`UrlRule` pluralizes controller IDs by default (`post` becomes `posts`); set `'pluralize' => false` if the project contract says otherwise. [YII ⚠]

## 2. Controller
```php
namespace app\modules\v1\controllers;

use yii\filters\auth\HttpBearerAuth;
use yii\filters\ContentNegotiator;
use yii\rest\ActiveController;
use yii\web\Response;

final class PostController extends ActiveController
{
    public $modelClass = \app\models\Post::class;

    public function behaviors(): array
    {
        $b = parent::behaviors();
        // Cors (if used) must come before authenticator; see yii2-react-integration
        $b['contentNegotiator'] = [
            'class' => ContentNegotiator::class,
            'formats' => ['application/json' => Response::FORMAT_JSON],
        ];
        $b['authenticator'] = ['class' => HttpBearerAuth::class];
        return $b;
    }

    public function actions(): array
    {
        $a = parent::actions();
        unset($a['delete']);                                      // disable what you do not expose
        $a['index']['prepareDataProvider'] = fn () => $this->indexProvider();   // define indexProvider(): returns an ActiveDataProvider (illustrative)
        return $a;
    }

    public function checkAccess($action, $model = null, $params = []): void
    {
        if ($action === 'update' && $model->author_id !== \Yii::$app->user->id) {
            throw new \yii\web\ForbiddenHttpException();
        }
    }
}
```
[YII ⚠] `checkAccess()` is invoked by the built-in CRUD actions; it is an empty hook by default. Verify in `vendor/yiisoft/yii2/rest/ActiveController.php`. For RBAC use `Yii::$app->user->can('updatePost', ['post' => $model])` (see `yii2-security`). Re-declaring `behaviors()` keys replaces defaults: re-check that `authenticator` and `rateLimiter` remain and that ordering is intended (`Cors` first). [YII ⚠]

## 3. Resource shaping
```php
public function fields(): array
{
    $f = parent::fields();
    unset($f['auth_key'], $f['password_hash'], $f['access_token']);
    return $f;
}
public function extraFields(): array { return ['author']; }   // ?expand=author
```
[YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-resources . Clients choose via `?fields=id,title&expand=author`. Eager load expanded relations to avoid N+1 (`with('author')`).

## 4. Pagination, sorting, filtering
- Default collection serializer adds headers `X-Pagination-Total-Count`, `X-Pagination-Page-Count`, `X-Pagination-Current-Page`, `X-Pagination-Per-Page` and a `Link` header; query params `page`, `per-page`, `sort`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-resources
- To get an envelope instead of a bare array: `public $serializer = ['class' => \yii\rest\Serializer::class, 'collectionEnvelope' => 'items'];` Then body is `{items, _links, _meta}`. [YII ⚠]
- Bound the page size: `new \yii\data\ActiveDataProvider(['query' => $q, 'pagination' => ['defaultPageSize' => 20, 'pageSizeLimit' => [1, 100]]])`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/output-pagination
- Sorting: restrict with `'sort' => ['attributes' => ['id', 'created_at', 'title'], 'defaultOrder' => ['id' => SORT_DESC]]`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/output-sorting
- Filtering: validate each filter through a search `Model` (`SearchPost`) or use `yii\data\ActiveDataFilter` (see guide page; available in 2.0.13+, confirm: `ls vendor/yiisoft/yii2/data/ActiveDataFilter.php`). [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-filtering-collections

## 5. Rate limiting (✔ verified against the guide page)
- Identity class implements `yii\filters\RateLimitInterface` with `getRateLimit($request, $action)` (returns `[max, seconds]`), `loadAllowance()` and `saveAllowance()`. [YII ✔] https://www.yiiframework.com/doc/guide/2.0/en/rest-rate-limiting
- `yii\rest\Controller` applies `yii\filters\RateLimiter` automatically once the identity implements the interface; exceeding the limit throws `yii\web\TooManyRequestsHttpException` (HTTP 429). [YII ✔]
- Default headers: `X-Rate-Limit-Limit`, `X-Rate-Limit-Remaining`, `X-Rate-Limit-Reset`; disable with `$behaviors['rateLimiter']['enableRateLimitHeaders'] = false`. [YII ✔]
- The guide suggests two table columns for allowance and timestamp, and notes cache/NoSQL storage as a performance option. [YII ✔]
- The identity-based limiter does not cover unauthenticated routes (login, register). Rate limit those at the reverse proxy/WAF or with a custom filter. [OPINION]

## 6. Versioning
Separate module per major version (`modules/v1`, `modules/v2`) with its own `controllerNamespace`; register in `modules`, route via `UrlRule` `controller => ['v1/post']`. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/rest-versioning Do not break a published contract inside a version.

## 7. Custom endpoint
```php
public function actionPublish(int $id)
{
    $post = Post::findOne($id) ?? throw new \yii\web\NotFoundHttpException();
    $this->checkAccess('publish', $post);
    $post->scenario = Post::SCENARIO_PUBLISH;
    if (!$post->publish()) { return $post; }   // serializer emits 422 + errors when the model hasErrors()
    return $post;
}
```
Route: `'PUT,PATCH v1/posts/<id:\d+>/publish' => 'v1/post/publish'` placed before the generic rule. [YII ⚠]
`throw ... ?? ` uses PHP 8.0 throw-expressions. [PHP]
