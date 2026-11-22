# Test stack for Yii 2.0 projects

Labels: [YII] [PHP] [PG] [PROJECT] [OPINION]. Status: ✔ opened, ⚠ recalled.

## Contents
1. Detect the stack
2. Test environment and database
3. Unit tests
4. Fixtures
5. Functional and API tests
6. Regression and coverage strategy

## 1. Detect the stack
```
grep -nE '"(codeception|phpunit)/' composer.json
ls codeception.yml phpunit.xml phpunit.xml.dist tests 2>/dev/null
vendor/bin/codecept --version 2>/dev/null; vendor/bin/phpunit --version 2>/dev/null
```
- Yii guide describes testing with Codeception as the default integration and PHPUnit as the base of unit tests. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/test-overview
- Official basic template (Packagist, ✔): Codeception ^5.0.0, codeception/module-yii2 ^1.1, module-asserts ^3.0, module-filesystem ^3.0, module-phpbrowser ^3.0, lib-innerbrowser ^4.0, verify ^3.0, c3 ^2.8, phpstan ^2.1, yii2-coding-standards ^3.0, yii2-debug ~2.1.0, yii2-faker ~2.0.0, yii2-gii ~2.2.0; template requires PHP >=8.2 and `yiisoft/yii2 ~2.0.54`. [PROJECT-relevant ✔ https://packagist.org/packages/yiisoft/yii2-app-basic]
- It documents suites `unit`, `functional`, `acceptance`, and runs with `vendor/bin/codecept run --env php-builtin` or `composer tests`. [✔ same page]
- Codeception 5 directory/namespace conventions differ from 4 (for example `tests/Support`); read existing tests and copy their style. [PROJECT]
- `codeception/module-rest` is not in that list; do not use `$I->sendGet()`-style REST helpers unless the module is installed. [✔ absence in list]

## 2. Test environment and database
- Separate DB, e.g. `config/test_db.php` merged into the test application config. Never share with dev. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/test-environment-setup
- Prepare the schema: `php yii_test migrate --interactive=0` or the project's command (`tests/bin/yii migrate`), whichever exists. [PROJECT]
- PostgreSQL test DB can be a second database on the same service (`app_test`); create it in an init script/Compose healthcheck-gated step rather than by hand. [OPINION]
- Set `YII_ENV=test` in the test bootstrap, with `YII_DEBUG` true. [YII ⚠]

## 3. Unit tests
- Test models/services in isolation; ActiveRecord tests may use the DB. Codeception `Unit` suite uses `\Codeception\Test\Unit` (4/5). [Codeception ⚠] https://codeception.com/docs
- Test validation per scenario:
```php
$m = new CreatePostForm(['title' => '']);
verify($m->validate())->false();             // verify() available when codeception/verify is installed
verify($m->getErrors())->arrayHasKey('title');
```
Use whatever assertion library the project already uses.

## 4. Fixtures
```php
final class UserFixture extends \yii\test\ActiveFixture
{
    public $modelClass = \app\models\User::class;
    public $dataFile = '@tests/_data/user.php';     // check actual alias in project
}
// in a Codeception unit test
public function _fixtures(): array { return ['users' => UserFixture::class]; }
```
- Fixtures reload table data before each test; `depends` can order fixtures. [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/test-fixtures
- Since 2.0.54 the fixture loader throws on missing fixtures instead of ignoring them. [YII ✔] https://www.yiiframework.com/news/748/yii-2-0-54
- PostgreSQL: after inserting explicit ids, advance sequences (`setval(pg_get_serial_sequence(...))`) or later inserts collide. Check whether your Yii version's `ActiveFixture::resetTable()` handles it. [PG ⚠] [YII ⚠]
- FK constraints: order fixtures by dependency; PostgreSQL enforces FKs immediately unless constraints are deferrable. [PG ⚠] https://www.postgresql.org/docs/17/sql-set-constraints.html

## 5. Functional and API tests
- Codeception `Yii2` module runs the app in-process; no web server needed. Config in `tests/Functional.suite.yml` (`configFile`). [YII ⚠] https://www.yiiframework.com/doc/guide/2.0/en/test-functional
- With only the `Yii2`, `Asserts`, `PhpBrowser` modules you can test controllers via `amOnRoute()`, `sendAjaxPostRequest()`, `seeResponseCodeIs()`; with the REST module installed prefer `haveHttpHeader`, `sendPost`, `seeResponseContainsJson`. [Codeception ⚠] check installed modules in `Functional.suite.yml`.
- Authenticated API tests: create the user/token via fixtures, send `Authorization: Bearer <token>` header; also test missing/expired/other-user tokens.
- Assert error contract (`yii2-api/references/error-contract.md`): status, JSON keys, field names.
- Avoid acceptance (browser) tests unless the project already runs them; they need Selenium/WebDriver. [✔ template README]

## 6. Regression and coverage strategy
- For every bug fix, add a failing test first, then fix. [OPINION]
- Priority order: authorization and validation, money/state transitions, queries with joins/filters, migrations (up/down on a fresh DB), then presentation.
- Coverage via Codeception `--coverage` needs Xdebug or PCOV; check `php -m`. Template documents `--coverage --coverage-html --coverage-xml`. [✔ template README; extension requirement ⚠] Use coverage to find untested branches, not as a target number. [OPINION]
- Static analysis (PHPStan) where already configured is a complementary gate, not a replacement for tests. [OPINION]
- CI: run migrations on a fresh PG 17 service container, then the suites; fail on any skipped-by-error suite.
