---
name: yii2-docker
description: Docker and Docker Compose guidance for running a Yii Framework 2.0 application with PHP 8.3 and PostgreSQL 17, covering PHP images and extensions, Composer in containers, environment variables, database connectivity, persistent volumes, networking, file permissions, development versus production configuration, health checks and resource limits. Use this skill whenever editing a Dockerfile or compose file for a Yii2 project, running yii or composer commands in containers, or diagnosing a container, database connection, permission or port problem, even if the user only says "it cannot connect to the database" or "dockerize this".
---

# Yii2 Docker

Target: containerized **Yii 2.0.x**, PHP 8.3, PostgreSQL 17. This skill never assumes container names, service names, ports or paths: read them from the project.

## When to activate
Dockerfile/compose edits, running commands in containers, DB connectivity, permissions, env vars, volumes, health checks, prod vs dev images. Do NOT activate for application code unrelated to the container.

## Safety rules (non-negotiable)
- Do NOT run destructive commands without explicit user approval naming the target: `docker compose down -v`, `docker volume rm/prune`, `docker system prune`, `docker rm -f` on data containers, `docker image prune -a`, deleting bind-mounted data, `DROP DATABASE`.
- Do NOT publish PostgreSQL to all interfaces without a stated need. If host access is required, bind to loopback (`127.0.0.1:5432:5432`) in dev only.
- Do NOT hardcode credentials in Dockerfile, compose, or code; use env files kept out of git or secrets.
- Preserve existing named volumes and data when editing compose files.

## Workflow
1. **Inspect** `Dockerfile*`, `docker-compose*.yml`/`compose*.y*ml`, `.env*`, `.dockerignore`, entrypoint scripts. Record service names, ports, volumes, networks, images and tags. Run `docker compose config` (read-only) to see the merged result if Docker is available.
2. **Identify the failure or goal** (build, start, connectivity, permissions, performance).
3. **Diagnose with read-only commands first**: `docker compose ps`, `docker compose logs --tail=100 <svc>`, `docker compose exec <svc> php -m`, `php -v`, `env | sort` (redact secrets in reports).
4. **Make the smallest change**; keep dev and prod concerns separate (override file or build target).
5. **Validate**: `docker compose config`, build, start, health status, `php yii migrate/history` or a DB ping from the app container.
6. **Report** what ran and what could not (no Docker daemon, no network).

## Coding standards
- Pin image tags (`php`, `postgres:17`), no `latest`. Official Yii images: `yiisoftware/yii2-php` with tags such as `8.3-apache`, `8.3-fpm`, `8.3-fpm-nginx` and `-min` variants; Alpine is documented as unsupported for those images. [✔ https://github.com/yiisoft/yii2-docker]
- App reaches PostgreSQL by **service name** on the Compose network (`DB_HOST=db`), never `localhost`.
- Gate startup on health: Postgres `pg_isready` healthcheck + `depends_on: condition: service_healthy`.
- Named volume for PostgreSQL data; app code bind-mounted only in dev.
- Writable dirs (`runtime/`, `web/assets/`) owned by the PHP user; fix with the image's documented user-id mechanism or build-time `chown`, not `chmod 777`.
- Xdebug only in dev images/targets.
- Composer in prod build: `--no-dev --optimize-autoloader`; no dev tooling in the final image.
- Details and templates: `references/docker-compose.md`.

## Common mistakes
- `DB_HOST=localhost` inside a container; wrong port (container 5432 vs host-mapped port).
- App starting before DB is ready, then migrations failing.
- Missing `pdo_pgsql` extension (symptom: `could not find driver`).
- Bind-mount permission mismatch causing `runtime/` write errors.
- Changing `POSTGRES_PASSWORD` after the volume exists (ignored; the data directory is already initialized).
- Baking `.env` or secrets into the image; forgetting `.dockerignore` (copies `vendor/`, `.git`, `runtime/`).
- Running `composer install` as root on a bind mount and leaving root-owned files.

## Security considerations
Non-root runtime user, minimal image, no secrets in layers or build args, no public DB port, internal network for DB, read-only root filesystem where feasible, keep images patched. See `yii2-security`.

## Verification requirements
- `docker compose config` passes; services healthy; `php -m` shows `pdo_pgsql`; the app can run a trivial query; migrations apply on a fresh DB.
- If Docker is unavailable, only static review was done; state so.

## Official documentation
- Yii2 Docker guide page: https://www.yiiframework.com/doc/guide/2.0/en/tutorial-docker
- Yii2 Docker images: https://github.com/yiisoft/yii2-docker
- PostgreSQL 17 docs: https://www.postgresql.org/docs/17/
- PHP PDO PostgreSQL: https://www.php.net/manual/en/ref.pdo-pgsql.php

## References
- [Compose, Dockerfile, connectivity and diagnostics](references/docker-compose.md)
