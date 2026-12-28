#!/usr/bin/env python3
"""Compares the Test and Production sign-in settings, so drift is caught before it reaches Production.

  python3 scripts/auth-parity-check.py                                        the app's real files
  python3 scripts/auth-parity-check.py --prod demo/config-drift-example.json  a file that has drifted

Exit code: 0 in sync, 1 drift found, 2 a file can't be read.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

APP = Path(__file__).resolve().parent.parent / "src" / "TsmDemoPortal"
COLOR = sys.stdout.isatty()
WIDTH = 46


def same(test, prod):
    return None if test == prod else "Must be the same in both. Sign-in would behave differently in Production."


def differ(test, prod):
    return None if test != prod else "Must be different. Production is pointing at Test's registration."


def same_list(test, prod):
    test, prod = set(test), set(prod)
    if test == prod:
        return None
    parts = [f"missing in Production: {', '.join(sorted(test - prod))}"] if test - prod else []
    parts += [f"only in Production: {', '.join(sorted(prod - test))}"] if prod - test else []
    return f"Must be the same in both ({'; '.join(parts)})."


def urls(test, prod):
    """Same paths, but each environment on its own host."""
    t, p = [urlsplit(u) for u in test], [urlsplit(u) for u in prod]
    if any(u.scheme != "https" or u.hostname in (None, "localhost", "127.0.0.1") for u in t + p):
        return "Every address must start with https:// and can't be localhost."
    if shared := {u.hostname for u in t} & {u.hostname for u in p}:
        return f"Production is using Test's address: {', '.join(sorted(shared))}."
    if sorted(u.path for u in t) != sorted(u.path for u in p):
        return "The paths after the host name must match."


# What to compare, and the rule for it. To compare one more setting, add a line.
CHECKS = [
    ("Client ID", "AzureAd", "ClientId", differ),
    ("Tenant ID", "AzureAd", "TenantId", differ),              # change to same if both environments share a tenant
    ("Sign-in host", "AzureAd", "Instance", differ),           # this one too
    ("Tenant domain", "AzureAd", "Domain", differ),            # and this one
    ("Callback path", "AzureAd", "CallbackPath", same),
    ("Sign-out path", "AzureAd", "SignedOutCallbackPath", same),
    ("Redirect URIs", "AuthContract", "RedirectUris", urls),
    ("Logout URIs", "AuthContract", "LogoutUris", urls),
    ("Scopes", "AuthContract", "Scopes", same_list),
    ("Token claims", "AuthContract", "TokenClaims", same_list),
]
KNOWN = {(section, key) for _, section, key, _ in CHECKS}
SECRET = re.compile(r"secret|password|certificate", re.I)
REAL_ID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)


def load(path):
    try:
        text = re.sub(r"^\s*//.*$", "", Path(path).read_text(encoding="utf-8"), flags=re.M)     # .NET allows // comment lines
        data = json.loads(text)
        return {(s, k): v for s in ("AzureAd", "AuthContract") for k, v in data[s].items()}
    except (OSError, ValueError, KeyError, AttributeError) as e:
        print(f"Can't read the sign-in settings in {path}: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)


def show(value):
    if value is None:
        return "(not set)"
    text = ", ".join(map(str, value)) if isinstance(value, list) else str(value)
    return text if len(text) <= WIDTH else text[:WIDTH - 3] + "..."


def compare(test, prod):
    rows = []
    for name, section, key, rule in CHECKS:
        t, p = test.get((section, key)), prod.get((section, key))
        rows.append((name, show(t), show(p), rule(t, p) if t and p else "Must be set in both files."))
    for where in sorted((test.keys() | prod.keys()) - KNOWN):
        t, p = test.get(where), prod.get(where)
        if not SECRET.search(where[1]):                        # secrets are reported below, without showing them
            rows.append((where[1], show(t), show(p), same(t, p)))
    found = {name: [k for (_, k), v in cfg.items() if v and (SECRET.search(k) or REAL_ID.search(str(v)))] for name, cfg in (("Test", test), ("Production", prod))}
    problems = [f"{name} has {', '.join(keys)}" for name, keys in found.items() if keys]
    rows.append(("No secrets or real IDs", *("found" if found[n] else "none" for n in found),
                 f"{'; '.join(problems)} in the file. Use a placeholder, and set the real value as an environment variable." if problems else None))
    return rows


def mark(ok):
    word = "PASS" if ok else "FAIL"
    return f"\033[{'32' if ok else '1;31'}m{word}\033[0m" if COLOR else word


def main():
    p = argparse.ArgumentParser(description="Compare Test and Production sign-in settings.")
    p.add_argument("--test", default=APP / "appsettings.Test.json")
    p.add_argument("--prod", default=APP / "appsettings.Production.json")
    a = p.parse_args()
    rows = compare(load(a.test), load(a.prod))
    failed = [r for r in rows if r[3]]
    print(f"Test:       {Path(a.test).name}\nProduction: {Path(a.prod).name}\n")
    widths = [max(len(r[i]) for r in [("Check", "Test", "Production"), *rows]) for i in range(3)]
    line = lambda cells, last: "  ".join(c.ljust(w) for c, w in zip(cells, widths)) + "  " + last
    print(line(("Check", "Test", "Production"), "Result"))
    print("  ".join("-" * w for w in [*widths, 6]))
    for r in rows:
        print(line(r, mark(not r[3])))
    if failed:
        print("\nWhat to fix:")
        for name, _, _, why in failed:
            print(f"  - {name}: {why}")
        print(f"\n{mark(False)}: {len(failed)} of {len(rows)} checks found drift. Fix these before promoting to Production.")
        return 1
    print(f"\n{mark(True)}: all {len(rows)} checks agree. Test and Production are in sync.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
