---
name: yii2-validation
description: Yii Framework 2.0 validation guidance for model rules, core validators, custom inline and class validators, scenarios, safe attributes and mass assignment, form and REST API input validation, server-side validation, matching database constraints and consistent error messages. Targets Yii 2.0.x only. Use this skill whenever adding or changing rules(), scenarios(), a validator, a form model, request-body or query-parameter checks, unique or exist checks, or validation error responses in a Yii2 app, even if the user only says "validate this field" or "reject bad input".
---

# Yii2 Validation

Target: **Yii 2.0.x** (`yii\validators\*`, `yii\base\Model`). Validation always runs on the server; client-side hints are optional UX.

## When to activate
Rules, scenarios, validators, mass assignment safety, API input checks, form models, error message format. Pair with `yii2-database` for constraints and `yii2-api` for the 422 response contract.

## Workflow
1. **Inspect** the model's existing `rules()`, `scenarios()`, and how controllers call `load()`.
2. **Define the input contract first**: which attributes, types, ranges, required-ness per scenario.
3. **Choose the model**: ActiveRecord if input equals the table row; a dedicated `yii\base\Model` form/request model when input differs, mixes tables, or includes privileged columns.
4. **Write rules** (`references/validators.md`): type first (`integer`, `string`, `boolean`), then range/format, then existence/uniqueness.
5. **Control assignment**: ensure only intended attributes are safe in each scenario.
6. **Mirror in the DB** (NOT NULL, UNIQUE, CHECK, FK) via migrations (`yii2-database`).
7. **Return errors consistently** (422 for APIs; field-keyed messages).
8. **Test** valid, invalid, boundary, and unauthorized-attribute cases (`yii2-testing`).

## Coding standards
- Validate on `load()` + `validate()`; never use raw `Yii::$app->request->post()` values.
- Explicit scenarios for create/update/privileged flows (`SCENARIO_CREATE`, `SCENARIO_UPDATE`).
- Use `skipOnEmpty`/`when` deliberately; know that most validators skip empty values unless `required`.
- Cast with `filter`/`trim` before validating when user input is whitespace-prone.
- `exist`/`unique` are application-level checks with a race window; keep the DB constraint authoritative.
- Messages via `Yii::t()` if the app is multilingual; otherwise plain strings, consistent tone, field-specific.

## Common mistakes
- Attributes missing from rules silently becoming unsafe (data dropped) or, via a lax `safe` rule, privileged fields becoming writable (`role`, `is_admin`, `owner_id`).
- Using `['field', 'safe']` as a shortcut for "validate later".
- Trusting `integer` to reject `"1.0"` or `"+5"` without testing JSON types; JSON `true` vs `"true"` vs `1`.
- Validating uniqueness case-sensitively on PostgreSQL where emails should be case-insensitive.
- Forgetting `load($data, '')` for flat JSON bodies (form name prefix mismatch).
- Putting validation in controllers or only in JS.

## Security considerations
Validation is an input-quality and mass-assignment control, not a substitute for output encoding or parameterized SQL. Allowlist sort/filter fields. Bound string lengths and array sizes (`each`, `max`) to avoid abuse. File uploads: validate extension AND MIME, size, store outside web root; see `yii2-security`.

## Verification requirements
- Unit-test rules with `validate()` per scenario; assert `getErrors()` keys.
- Check each validator class exists: `ls vendor/yiisoft/yii2/validators/`.

## Official documentation
- Input validation: https://www.yiiframework.com/doc/guide/2.0/en/input-validation
- Core validators: https://www.yiiframework.com/doc/guide/2.0/en/tutorial-core-validators
- Models (scenarios, safe attributes): https://www.yiiframework.com/doc/guide/2.0/en/structure-models
- Forms: https://www.yiiframework.com/doc/guide/2.0/en/input-forms

## References
- [Validators, scenarios and patterns](references/validators.md)
