# Docker reference for Yii 2.0 + PostgreSQL 17

Labels: [YII] [PHP] [PG] [DOCKER] [PROJECT] [OPINION]. Status: ✔ opened, ⚠ recalled. Docker docs URLs below were not fetched; run `.agents/tools/validate-skills.py --check-urls` with network.
Everything here is a **template to adapt to the inspected project**; never overwrite an existing compose file wholesale.

## Contents
1. Facts established while authoring
2. Compose template (dev)
3. Production differences
4. Dockerfile sketch
5. Connectivity diagnosis tree
6. Permissions
7. Health checks and resources
8. Destructive commands (need approval)

## 1. Facts established
- Official images repo `yiisoft/yii2-docker`, Docker Hub `yiisoftware/yii2-php`; weekly builds; tags include `8.3-apache`, `8.3-fpm`, `8.3-fpm-nginx` and `-min` forms; Alpine unsupported due to PHP requirement issues and failing framework tests; `PHP_ENABLE_XDEBUG` toggles Xdebug (not in `-min`). [✔ https://github.com/yiisoft/yii2-docker]
- The images contain extensions required by Yii 2 but not framework code; whether `pdo_pgsql` is included must be checked per tag with `php -m`. [✔ README wording; extension list ⚠]
- Official basic template README documents `docker-compose run --rm php composer install`. [✔ https://packagist.org/packages/yiisoft/yii2-app-basic]
- Template requires PHP >=8.2; framework 2.0.55 notes say framework supports PHP 7.4+. [✔ Packagist, ✔ https://www.yiiframework.com/news/802/yii-2-0-55]

## 2. Compose template (dev)
```yaml
# Adapt names/ports to the existing project. Do not add if one already exists.
services:
  app:
    build: { context: ., target: dev }        # or image: yiisoftware/yii2-php:8.3-fpm-nginx  [verify tag exists]
    environment:
      DB_HOST: db
      DB_PORT: "5432"
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
      COOKIE_VALIDATION_KEY: ${COOKIE_VALIDATION_KEY}
      YII_ENV: dev
      YII_DEBUG: "true"
    volumes:
      - .:/app                               # dev only
    depends_on:
      db: { condition: service_healthy }
    ports:
      - "8080:80"                            # choose a free host port; check with the project
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data      # PG 17 image data path; confirm in the image docs for the tag you pin [⚠]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10
    # no 'ports:' for db by default. If host access is needed in dev: "127.0.0.1:5432:5432"
volumes:
  pgdata:
```
- `depends_on.condition: service_healthy` is Compose Spec behavior. [DOCKER ⚠] https://docs.docker.com/reference/compose-file/services/#depends_on
- `$$` escapes `$` so the container shell, not Compose, expands it. [DOCKER ⚠]
- Put real values in an untracked `.env`; commit `.env.example` only. [OPINION]
- The DB host seen by the app is the service name `db` (or whatever the project names it). [DOCKER ⚠] https://docs.docker.com/compose/how-tos/networking/

## 3. Production differences
- Build target `prod`: no bind mounts, `YII_ENV=prod`, `YII_DEBUG=false`, Composer `--no-dev --optimize-autoloader`, no Xdebug, OPcache on.
- Secrets from the orchestrator/secret store or env injected at deploy, not baked into images.
- DB is usually managed or on an internal-only network; no published port.
- Run migrations as an explicit deploy step (`php yii migrate --interactive=0`), not on every container start, unless the project chooses otherwise. [OPINION]
- Serve static assets via the web server/CDN; PHP-FPM behind nginx for the `-fpm` images. [OPINION]
- Resource limits (CPU/memory) in the orchestrator, and PHP-FPM `pm.max_children` sized to memory ÷ per-worker footprint. [DOCKER ⚠ + PHP ⚠] https://www.php.net/manual/en/install.fpm.configuration.php

## 4. Dockerfile sketch (multi-stage)
```dockerfile
ARG PHP_TAG=8.3-fpm            # pin exact tag the project uses
FROM composer:2 AS vendor       # pin version in real use
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --prefer-dist --no-scripts --optimize-autoloader

FROM yiisoftware/yii2-php:${PHP_TAG} AS prod   # verify tag exists on Docker Hub
WORKDIR /app
COPY --chown=www-data:www-data . /app
COPY --from=vendor --chown=www-data:www-data /app/vendor /app/vendor
USER www-data
```
Use a `.dockerignore` excluding `.git`, `vendor` (when installed in-image), `runtime/*`, `web/assets/*`, `.env*`, `node_modules`. [DOCKER ⚠] https://docs.docker.com/build/concepts/context/#dockerignore-files
Verify the base image already provides `www-data` and the extensions you need before relying on this sketch. [PROJECT]

## 5. Connectivity diagnosis tree (read-only first)
1. `docker compose ps` — is `db` healthy? If not: `docker compose logs --tail=100 db`.
2. From the app container: `php -m | grep -i pdo_pgsql`. Missing → image lacks the extension: install `pdo_pgsql` (with `libpq-dev`) in the Dockerfile.
3. `env | grep DB_` (redact password in reports). `DB_HOST` must be the Compose service name.
4. Name resolution: `getent hosts db` (or `ping -c1 db`). Failure → different networks or wrong service name.
5. Port: inside the network it is the container port (5432), not the host-mapped one.
6. Credentials: if `POSTGRES_*` changed after first start, the existing volume keeps the old role/password. Do NOT delete the volume without approval; instead `ALTER ROLE` via `psql`, or ask the user to approve recreating the volume.
7. `SQLSTATE[08006]`/`connection refused`: DB not ready or wrong host/port; `FATAL: password authentication failed`: credentials; `FATAL: database "x" does not exist`: create it or fix `DB_NAME`; `could not find driver`: step 2. [PG/PDO ⚠]
8. Test from the app: `php yii` command or a tiny `php -r` PDO connect using the env values (without echoing the password).
9. Host-side tools connecting to a published port use `127.0.0.1:<host-port>`, not the service name.

## 6. Permissions
- Directories `runtime/` and `web/assets/` must be writable by the PHP process user. A fork of the Yii2 Docker repo documents a `PHP_USER_ID` option for matching the host UID; this was NOT confirmed for the official `yiisoftware/yii2-php` images, so check the image docs for the tag you pin. [⚠ unconfirmed for official images]
- Prefer matching UID/GID over `chmod 777`. Avoid running Composer as root on bind mounts. [OPINION]
- Named volumes get ownership from the image on first use; bind mounts keep host ownership.

## 7. Health checks and resources
- DB: `pg_isready` (above). [PG ⚠] https://www.postgresql.org/docs/17/app-pg-isready.html
- App: an HTTP check against a lightweight unauthenticated route (e.g. `/health` returning 200 after a DB `SELECT 1`) using a tool actually present in the image (`curl` may not be). Verify with `docker compose exec app which curl wget`. [OPINION]
- Limits: set per-service memory/CPU limits in the environment's orchestrator; start from measured usage, not guesses. [OPINION]
- PHP `memory_limit` and FPM children must fit under the container memory limit. [PHP ⚠]

## 8. Destructive commands (explicit approval required)
`docker compose down -v`, `docker volume rm|prune`, `docker system prune`, `docker rm -f` of stateful containers, deleting bind-mounted data directories, `DROP DATABASE`/`DROP SCHEMA`, `TRUNCATE`. Ask first, name the exact object and the data it holds, and offer a backup (`pg_dump`) step.
