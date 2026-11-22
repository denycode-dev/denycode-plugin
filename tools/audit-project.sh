#!/usr/bin/env bash
# READ-ONLY audit of a Yii2 project. Writes nothing, installs nothing, changes nothing.
# Usage: .agents/tools/audit-project.sh [project-root]   (default: current directory)
set -u
ROOT="${1:-.}"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 2; }

have() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n## %s\n' "$1"; }
show() { [ -f "$1" ] && echo "found: $1" || echo "MISSING: $1"; }

echo "# Yii2 project audit (read-only)"
echo "root: $(pwd)"
echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"

section "1. Framework and PHP (composer.json / composer.lock)"
show composer.json; show composer.lock
if [ -f composer.json ]; then
  if have jq; then
    echo "require.php: $(jq -r '.require.php // "not set"' composer.json)"
    echo "require.yiisoft/yii2: $(jq -r '.require["yiisoft/yii2"] // "not set"' composer.json)"
    echo "config.platform.php: $(jq -r '.config.platform.php // "not set"' composer.json)"
    echo "--- require"; jq -r '.require // {} | to_entries[] | "\(.key) \(.value)"' composer.json
    echo "--- require-dev"; jq -r '."require-dev" // {} | to_entries[] | "\(.key) \(.value)"' composer.json
  else
    echo "(jq not found; showing raw grep)"
    grep -nE '"(php|yiisoft/[^"]+|codeception/[^"]+|phpunit/[^"]+|phpstan/[^"]+)"' composer.json
  fi
fi
if [ -f composer.lock ]; then
  if have jq; then
    echo "--- locked versions (yii-related, test tools)"
    jq -r '[.packages[], .["packages-dev"][]?] | map(select(.name|test("^yiisoft/|^codeception/|^phpunit/|^phpstan/"))) | .[] | "\(.name) \(.version)"' composer.lock
  else
    grep -A1 -E '"name": "yiisoft/yii2"' composer.lock
  fi
fi
section "1b. Runtime PHP (host; may differ from container)"
if have php; then php -v | head -1; php -m | grep -iE '^(pdo_pgsql|pgsql|intl|mbstring|openssl)$' | sort | tr '\n' ' '; echo; else echo "php not found on host (check inside the app container)"; fi

section "2. Template detection"
if [ -d frontend ] && [ -d backend ] && [ -d common ]; then echo "looks like: ADVANCED template (frontend/backend/common)"
elif [ -d controllers ] && [ -d models ] && [ -d config ] && [ -d web ]; then echo "looks like: BASIC template (controllers/models/config/web)"
else echo "looks like: CUSTOM structure"; fi
echo "top-level entries:"; ls -1A | head -60

section "3. Config files"
for f in config/web.php config/console.php config/db.php config/test_db.php config/params.php config/test.php common/config/main.php common/config/main-local.php; do [ -e "$f" ] && echo "found: $f"; done
echo "--- DB DSN lines (passwords are NOT printed)"
grep -rnE "'dsn'|\"dsn\"" config common/config 2>/dev/null | sed -E 's/(password|pass)[^,]*/\1 [redacted]/I' | head -10
echo "--- migration config"
ls -d migrations console/migrations 2>/dev/null; grep -rn "migrationNamespaces\|migrationPath" config console/config 2>/dev/null | head -5

section "4. Tests and quality tooling"
ls -d tests codeception.yml phpunit.xml phpunit.xml.dist phpstan.neon phpstan.neon.dist .php-cs-fixer.php .php-cs-fixer.dist.php phpcs.xml 2>/dev/null
ls tests 2>/dev/null | head -20
ls .github/workflows .gitlab-ci.yml 2>/dev/null

section "5. Docker"
ls -1 Dockerfile* docker-compose*.y*ml compose*.y*ml .dockerignore .env.example 2>/dev/null
if have docker && ls docker-compose*.y*ml compose*.y*ml >/dev/null 2>&1; then
  echo "--- docker compose config --services (read-only)"; docker compose config --services 2>&1 | head -20
else echo "docker CLI unavailable or no compose file: static review only"; fi
echo "--- FROM / image / ports lines"
grep -nE '^\s*(FROM|image:|ports:|-\s*"?[0-9]+:[0-9]+)' Dockerfile* docker-compose*.y*ml compose*.y*ml 2>/dev/null | head -30

section "6. Secrets hygiene (names only, no values)"
tracked=$(git ls-files 2>/dev/null | grep -E '(^|/)\.env($|\.)' | grep -v example)
if [ -n "$tracked" ]; then echo "WARNING: tracked .env-like files:"; echo "$tracked"; else echo "no tracked .env files (or not a git repo)"; fi
cfgdirs=$(ls -d config common/config 2>/dev/null)
if [ -n "$cfgdirs" ]; then
  hits=$(grep -rEl "cookieValidationKey'[[:space:]]*=>[[:space:]]*'[^']{8,}'" $cfgdirs 2>/dev/null)
  if [ -n "$hits" ]; then echo "WARNING: literal cookieValidationKey in:"; echo "$hits"; else echo "no literal cookieValidationKey found"; fi
fi

section "7. Existing agent instructions"
ls AGENTS.md CLAUDE.md .agents 2>/dev/null

section "8. Compatibility notes to fill in manually"
echo "- Compare composer.lock yiisoft/yii2 version with the 2.0.55 target; report a conflict, do not change it."
echo "- Compare PHP (container) with composer.json require.php and 8.3."
echo "- Confirm DB driver is pgsql and server is PostgreSQL 17 (psql -c 'select version()' inside the db container)."
