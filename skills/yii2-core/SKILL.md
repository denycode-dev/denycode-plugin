---
name: yii2-core
description: Yii Framework 2.0 application architecture guidance covering MVC, controllers and actions, models and scenarios, views and layouts, modules, application components, the dependency injection container, behaviors, events and configuration files. Targets Yii 2.0.x only, never Yii 1.1, Yii3 or Yii 22. Use this skill whenever creating or changing a Yii2 controller, model, view, module, component, behavior, config/web.php or config/console.php, or when deciding where code belongs in a Yii2 app, even if the user only says "add a page", "add a service" or "refactor this controller".
---

# Yii2 Core

Target: **Yii Framework 2.0.x** (project target 2.0.55, PHP 8.3). Namespaces start with `yii\`. If you see `Yiisoft\`, `yiisoft/yii-*` packages or PSR-15 middleware, that is Yii3 and does not apply here.

## When to activate
- Creating or editing controllers, actions, models, views, layouts, modules, components, behaviors, event handlers, or application config.
- Deciding where business logic lives or how to wire a service.

Do NOT activate for: SQL/ActiveRecord/migrations (use `yii2-database`), REST endpoints (`yii2-api`), auth/RBAC/CSRF (`yii2-security`), validation rules (`yii2-validation`), tests, Docker, or React work. Combine skills when a task spans several.

## Workflow
1. **Inspect first.** Run `.agents/tools/audit-project.sh` (read-only) or read `composer.json`, `composer.lock`, `config/`, and the directory layout. Determine basic template, advanced template (`frontend/`, `backend/`, `common/`), or custom structure. Never assume the advanced template.
2. **Match existing conventions** (namespaces, folder names, config split) before introducing anything new.
3. **Locate the right layer** using `references/architecture.md` (controller vs model vs service vs component vs behavior).
4. **Implement the smallest change** that fits the existing structure. Keep controllers thin.
5. **Wire configuration** through `config/*.php`; read secrets from environment, not literals (`references/config-and-di.md`).
6. **Verify** (see below) and report anything you could not run.

## Coding standards
- PSR-12 baseline. PHP 8.3 syntax is allowed only if `composer.json` `require.php` permits it; the framework itself supports PHP 7.4+, so check before using 8.x-only syntax in a shared codebase.
- Yii naming: `FooBarController` is route `foo-bar`; `actionViewDetail` is action `view-detail`; models are singular nouns; tables are snake_case.
- One class per file, PSR-4 namespace matching the `@app` alias or the project's `autoload` map.
- Controllers: access rules and verb filters in `behaviors()`, input via `Model::load()`, no SQL, no business rules.
- Services/components: plain classes with constructor injection; register in config only when it removes real coupling. Avoid `Yii::$app` inside domain classes (hidden dependency).
- Views: encode every dynamic value with `Html::encode()`; no queries in views.
- Do not add abstractions (repositories, command buses) unless the project already uses them or the user asks. [OPINION]

## Common mistakes
- Copying Yii3 or Yii 1.1 snippets (`CController`, `Yii::app()`, `Yiisoft\...`).
- Using `Yii::$app->request->post()` raw instead of `load()` + `validate()`.
- Putting business logic in `actionX` or `beforeAction`.
- Overriding `init()` without `parent::init()`; overriding `behaviors()` without merging `parent::behaviors()`.
- Unsafe mass assignment from missing scenario/`safe` handling (see `yii2-validation`).
- Editing `vendor/` or committing a real `cookieValidationKey` / DB password.

## Security considerations
Authorization belongs in `AccessControl`/RBAC checks on the server, never only in the view. Never render user input unencoded. Hand off to `yii2-security` for any auth, session, CSRF or cookie change.

## Verification requirements
- Confirm every Yii API you use exists in the installed version: `grep -rn "function <name>" vendor/yiisoft/yii2/`.
- Run `php -l <file>` on changed PHP files and the project's static analysis/test commands if present (see `yii2-testing`). Inside Docker, run them in the app container.
- If something cannot be executed, say so explicitly; never claim a pass.

## Official documentation (Yii 2.0 guide)
- Application structure: https://www.yiiframework.com/doc/guide/2.0/en/structure-overview
- Controllers: https://www.yiiframework.com/doc/guide/2.0/en/structure-controllers
- Models: https://www.yiiframework.com/doc/guide/2.0/en/structure-models
- Views: https://www.yiiframework.com/doc/guide/2.0/en/structure-views
- Modules: https://www.yiiframework.com/doc/guide/2.0/en/structure-modules
- Application components: https://www.yiiframework.com/doc/guide/2.0/en/structure-application-components
- DI container: https://www.yiiframework.com/doc/guide/2.0/en/concept-di-container
- Behaviors: https://www.yiiframework.com/doc/guide/2.0/en/concept-behaviors
- Events: https://www.yiiframework.com/doc/guide/2.0/en/concept-events

## References
- [Architecture and layering](references/architecture.md)
- [Configuration and dependency injection](references/config-and-di.md)
