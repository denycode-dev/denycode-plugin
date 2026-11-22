---
name: yii2-testing
description: Yii Framework 2.0 testing guidance for PHPUnit and Codeception compatibility, unit, functional and API integration tests, database tests, fixtures, test environment configuration, regression and coverage strategy. Targets Yii 2.0.x only and recommends only test dependencies that are verified in the actual project. Use this skill whenever writing, fixing, running or planning tests for a Yii2 app, adding fixtures, setting up a test database, or when the user asks to "test this", "add coverage" or "make sure nothing broke".
---

# Yii2 Testing

Target: **Yii 2.0.x** with whatever test stack the project already has. Never assume Codeception or PHPUnit versions; read `composer.json` / `composer.lock` first.

## When to activate
Writing or running tests, fixtures, test DB/config, CI test commands, regression checks after a change. Pair with the skill that owns the code under test.

## Workflow
1. **Detect the stack** (`references/test-stack.md`): `require-dev`, `codeception.yml`, `tests/` layout, `phpunit.xml(.dist)`, existing suites, CI config.
2. **Detect the test database**: `config/test_db.php` or equivalent. Confirm it is a separate database from dev/prod before running anything that writes.
3. **Find the run command** in README/composer scripts/CI. Run it inside the app container when the project is Dockerized.
4. **Establish a baseline** by running the relevant suite before changing code; record failures that pre-exist.
5. **Write tests that assert behavior**: business rules, validation failures, authorization boundaries, DB effects.
6. **Use fixtures** for repeatable data (`yii\test\ActiveFixture`), not shared mutable state.
7. **Run again** after the change; report exact commands and outcomes.
8. **If tests cannot run** (no DB, no network, missing extension), say precisely why and what was verified instead.

## Coding standards
- One behavior per test; names describe behavior (`rejectsDuplicateEmailCaseInsensitively`).
- Arrange data via fixtures or factories already in the project; do not depend on test order.
- Assert on status codes AND JSON shape for API tests; assert on DB rows for write paths.
- Cover: happy path, validation failure (422), unauthenticated (401), forbidden (403), not found (404), and an edge case per rule.
- Do not mock the database for repository-like or query logic; use the real PG test DB. [OPINION]
- Keep tests deterministic: no wall-clock, random, or network dependence without control.

## Dependency policy
- Only use packages already in `composer.json`/`composer.lock`. If a needed module is missing (for example a REST module), tell the user and ask before adding it.
- Reference data point: current official `yii2-app-basic` dev-requires Codeception ^5 with module-yii2, module-asserts, module-filesystem, module-phpbrowser, lib-innerbrowser and verify, and PHPStan ^2.1 [YII ✔ https://packagist.org/packages/yiisoft/yii2-app-basic]. Your project may differ; the audit decides.

## Common mistakes
- Running tests against the development database.
- Forgetting to apply migrations to the test DB before the suite.
- Fixtures inserting explicit ids on PostgreSQL then later inserts hitting sequence conflicts (reset sequences).
- Using an old Codeception 2/3/4 API in a Codeception 5 project (namespaces/`Support` dirs differ).
- Asserting only `200` without checking the body or DB.
- Mixing real HTTP calls and in-process (`Yii2` module) requests without realizing sessions/DB transactions differ.

## Security considerations
Tests must not contain real credentials; use dummy keys via test config/env. Include authorization-boundary and mass-assignment tests for security-relevant code (`yii2-security`).

## Verification requirements
State, for every test claim: command, environment (container or host), result. Mark anything unexecuted as NOT RUN.

## Official documentation
- Testing overview: https://www.yiiframework.com/doc/guide/2.0/en/test-overview
- Environment setup: https://www.yiiframework.com/doc/guide/2.0/en/test-environment-setup
- Unit tests: https://www.yiiframework.com/doc/guide/2.0/en/test-unit
- Functional tests: https://www.yiiframework.com/doc/guide/2.0/en/test-functional
- Acceptance tests: https://www.yiiframework.com/doc/guide/2.0/en/test-acceptance
- Fixtures: https://www.yiiframework.com/doc/guide/2.0/en/test-fixtures

## References
- [Test stack detection, fixtures, API tests, coverage](references/test-stack.md)
