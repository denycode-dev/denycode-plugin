#!/usr/bin/env python3
"""Validate the Yii2 skills pack. Standard library + PyYAML (optional).

Usage:
  python3 .agents/tools/validate-skills.py [skills_dir] [--check-urls] [--json out.json]

Checks (each reported with PASS/FAIL/WARN and evidence; nothing is assumed):
  frontmatter, name/dir match, description limits, one SKILL.md per skill,
  allowed subdirectories, SKILL.md length, relative links, unlinked references,
  URL classification (guide slugs vs. the index fetched at authoring time),
  optional live URL check, Yii3/Yii22/Yii1 API leakage, MySQL-isms in code fences.
"""
import json, re, sys, os, urllib.request, urllib.error
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

# Guide slugs present in https://www.yiiframework.com/doc/guide/2.0/en at authoring time (2026-11-22).
VERIFIED_GUIDE_SLUGS = set("""
intro-yii intro-upgrade-from-v1 start-prerequisites start-installation start-workflow start-hello start-forms
start-databases start-gii start-looking-ahead structure-overview structure-entry-scripts structure-applications
structure-application-components structure-controllers structure-models structure-views structure-modules
structure-filters structure-widgets structure-assets structure-extensions runtime-overview runtime-bootstrapping
runtime-routing runtime-requests runtime-responses runtime-sessions-cookies runtime-handling-errors runtime-logging
concept-components concept-properties concept-events concept-behaviors concept-configurations concept-aliases
concept-autoloading concept-service-locator concept-di-container db-dao db-query-builder db-active-record db-migrations
input-forms input-validation input-file-upload input-tabular-input input-multiple-models input-form-javascript
output-formatting output-pagination output-sorting output-data-providers output-data-widgets output-client-scripts
output-theming security-overview security-authentication security-authorization security-passwords
security-cryptography security-best-practices caching-overview caching-data caching-fragment caching-page caching-http
rest-quick-start rest-resources rest-controllers rest-filtering-collections rest-routing rest-response-formatting
rest-authentication rest-rate-limiting rest-versioning rest-error-handling test-overview test-environment-setup
test-unit test-functional test-acceptance test-fixtures tutorial-start-from-scratch tutorial-console
tutorial-core-validators tutorial-docker tutorial-i18n tutorial-mailing tutorial-performance-tuning
tutorial-shared-hosting tutorial-template-engines tutorial-yii-integration tutorial-yii-as-micro-framework
helper-overview helper-array helper-html helper-json helper-url
""".split())
# Other URLs that were actually opened/returned by search while authoring.
VERIFIED_OTHER_PREFIXES = (
    "https://www.yiiframework.com/doc/guide/2.0/en",
    "https://www.yiiframework.com/release-cycle",
    "https://www.yiiframework.com/news/802/yii-2-0-55",
    "https://www.yiiframework.com/news/748/yii-2-0-54",
    "https://www.yiiframework.com/news/727/yii-2-0-53",
    "https://packagist.org/packages/yiisoft/yii2-app-basic",
    "https://github.com/yiisoft/yii2-docker",
    "https://www.yiiframework.com/extension/yiisoft/yii2-debug/doc/guide",
    "https://www.yiiframework.com/security",
    "https://agentskills.io/specification",
    "https://antigravity.google/docs/skills",
    "https://www.yiiframework.com/doc/api/2.0/yii-filters-ratelimiter",
    "https://www.yiiframework.com/doc/api/2.0/yii-filters-ratelimitinterface",
    "https://www.yiiframework.com/doc/api/2.0/yii-rest-controller",
    "https://www.yiiframework.com/doc/api/2.0/yii-web-toomanyrequestshttpexception",
)
ALLOWED_SUBDIRS = {"references", "scripts", "assets"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"https?://[^\s)>\]`'\"]+")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"```[a-zA-Z]*\n(.*?)```", re.S)
LEAK = [r"Yiisoft\\", r"yiisoft/yii-(?!2)", r"Yii::app\(\)", r"\bCController\b", r"\bCActiveRecord\b",
        r"/guide/22\.0", r"yiisoft\.github\.io", r"/doc/api/3\.0", r"/guide/1\.1"]
NEGATION = re.compile(r"(?i)\b(not|never|do not|don't|avoid|instead|mistake|yii3|yii 22|yii 1\.1|1\.1)\b")
MYSQLISM = [r"AUTO_INCREMENT", r"ENGINE\s*=", r"\btinyint\b", r"ON DUPLICATE KEY", r"UNSIGNED"]

results = []
def rec(status, check, where, detail=""):
    results.append({"status": status, "check": check, "where": str(where), "detail": detail})

def parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m: return None, text
    raw = m.group(1)
    if yaml:
        try: return yaml.safe_load(raw), text[m.end():]
        except yaml.YAMLError as e: return ("YAMLERROR", str(e)), text[m.end():]
    d = {}
    for line in raw.splitlines():
        if ":" in line:
            k, v = line.split(":", 1); d[k.strip()] = v.strip()
    return d, text[m.end():]

def check_url_live(url):
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "skills-validator"})
        with urllib.request.urlopen(req, timeout=15) as r: return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception as e: return f"ERR {type(e).__name__}"

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    live = "--check-urls" in sys.argv
    jpath = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    if jpath and jpath in args: args.remove(jpath)
    root = Path(args[0] if args else ".agents/skills")
    if not root.is_dir(): print(f"no such dir: {root}"); sys.exit(2)
    if not yaml: rec("WARN", "pyyaml", root, "PyYAML missing; used a minimal parser (less strict)")

    skills = sorted(p for p in root.iterdir() if p.is_dir())
    rec("PASS" if skills else "FAIL", "skills-found", root, f"{len(skills)} skill directories: {[p.name for p in skills]}")
    all_urls = {}
    for sd in skills:
        sm = [p for p in sd.iterdir() if p.is_file() and p.name.lower() == "skill.md"]
        exact = [p for p in sm if p.name == "SKILL.md"]
        rec("PASS" if len(exact) == 1 and len(sm) == 1 else "FAIL", "exactly-one-SKILL.md", sd, f"found {[p.name for p in sm]}")
        if not exact: continue
        for sub in [p for p in sd.iterdir() if p.is_dir()]:
            rec("PASS" if sub.name in ALLOWED_SUBDIRS else "FAIL", "allowed-subdir", sub)
        text = exact[0].read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if fm is None or (isinstance(fm, tuple)):
            rec("FAIL", "frontmatter", exact[0], "missing or invalid YAML" + (f": {fm[1]}" if isinstance(fm, tuple) else "")); continue
        name, desc = fm.get("name"), fm.get("description")
        rec("PASS" if isinstance(name, str) and NAME_RE.match(name) and len(name) <= 64 else "FAIL", "name-format", exact[0], str(name))
        rec("PASS" if name == sd.name else "FAIL", "name-matches-dir", exact[0], f"{name} vs {sd.name}")
        ok = isinstance(desc, str) and 1 <= len(desc) <= 1024
        rec("PASS" if ok else "FAIL", "description-length", exact[0], f"{len(desc) if isinstance(desc, str) else 'n/a'} chars (max 1024)")
        rec("PASS" if isinstance(desc, str) and not re.search(r"[<>]", desc) else "FAIL", "description-no-angle-brackets", exact[0])
        rec("PASS" if isinstance(desc, str) and "2.0" in desc else "WARN", "description-states-yii-2.0", exact[0])
        extra = set(fm) - {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
        rec("PASS" if not extra else "WARN", "unknown-frontmatter-keys", exact[0], str(sorted(extra)))
        n = len(text.splitlines())
        rec("PASS" if n <= 500 else "FAIL", "SKILL.md-lines<=500", exact[0], f"{n} lines")
        approx_tokens = len(body) // 4
        rec("PASS" if approx_tokens < 5000 else "WARN", "SKILL.md-approx-tokens<5000", exact[0], f"~{approx_tokens}")
        for sec in ["When to activate", "Workflow", "Coding standards", "Common mistakes", "Security considerations", "Verification requirements", "Official documentation", "References"]:
            rec("PASS" if re.search(rf"^##+\s+{re.escape(sec)}", body, re.M) else "FAIL", f"section:{sec}", exact[0])

        linked = set()
        for md in [exact[0]] + sorted(sd.glob("references/*.md")):
            t = md.read_text(encoding="utf-8")
            for href in LINK_RE.findall(t):
                if href.startswith(("http://", "https://", "#", "mailto:")): continue
                target = (md.parent / href.split("#")[0]).resolve()
                good = target.exists()
                rec("PASS" if good else "FAIL", "relative-link-resolves", md, href)
                if md == exact[0] and good: linked.add(target)
            for u in URL_RE.findall(t): all_urls.setdefault(u.rstrip(".,;"), set()).add(str(md))
            fences = "\n".join(FENCE_RE.findall(t))
            for pat in MYSQLISM:
                if re.search(pat, fences, re.I): rec("FAIL", "mysql-ism-in-code", md, pat)
            for i, line in enumerate(t.splitlines(), 1):
                if any(re.search(pat, line) for pat in LEAK):
                    rec("WARN" if NEGATION.search(line) else "FAIL", "yii3/22/1.1-leak", f"{md}:{i}", line.strip()[:120])
        for ref in sd.glob("references/*.md"):
            rec("PASS" if ref.resolve() in linked else "FAIL", "reference-linked-from-SKILL.md", ref)
        rec("PASS" if (sd / "references").is_dir() and any((sd / "references").iterdir()) else "FAIL", "has-references", sd)

    # URL classification
    for u, where in sorted(all_urls.items()):
        if re.match(r"https?://([a-z0-9.-]+\.)?example\.(com|org)", u): continue   # placeholder
        m = re.match(r"https://www\.yiiframework\.com/doc/guide/2\.0/en/([a-z0-9-]+)", u)
        if m:
            rec("PASS" if m.group(1) in VERIFIED_GUIDE_SLUGS else "FAIL", "guide-url-in-fetched-index", u)
        elif u.startswith(VERIFIED_OTHER_PREFIXES):
            rec("PASS", "url-seen-during-authoring", u)
        else:
            rec("WARN", "url-not-opened-during-authoring", u, "not verified offline; run with --check-urls")
        if live:
            code = check_url_live(u)
            rec("PASS" if code == 200 else "WARN", "url-live-status", u, str(code))

    counts = {s: sum(1 for r in results if r["status"] == s) for s in ("PASS", "FAIL", "WARN")}
    for r in results:
        if r["status"] != "PASS": print(f'{r["status"]:4} {r["check"]:34} {r["where"]}  {r["detail"]}')
    print(f"\nSUMMARY: {counts}  (live URL check {'ON' if live else 'OFF'})")
    if jpath: Path(jpath).write_text(json.dumps({"summary": counts, "live": live, "results": results}, indent=1))
    sys.exit(1 if counts["FAIL"] else 0)

if __name__ == "__main__":
    main()
