#!/usr/bin/env python3
"""Check provider pricing pages against ledger/rates.json and flag differences.

    python3 ledger/check_rates.py            report only (exit 1 if anything differs)
    python3 ledger/check_rates.py --apply    confirm each change, then rates_verified

Reads the real layout: rates live at providers.<provider>.models.<model>.<unit>,
page URLs come from the top-level `sources` block, and a completed check updates
the top-level `rates_verified` date that report.py warns on.

None of the providers has a pricing API, so this scrapes. Patterns will need
tuning against the live pages; a page rendered by JavaScript, or a pattern that
misses, is reported as "not found" and never guessed. Nothing is written without
--apply and a yes at each prompt. Standard library only.

ElevenLabs is recorded in credits (dollars per 1,000 credits at the plan rate),
not per product, so it is not scraped: its rate changes with the plan, not the
pricing page. Check it by hand against the plan you pay for.
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

RATES_PATH = Path(__file__).with_name("rates.json")
UA = "Mozilla/5.0 (middlewatch rate check)"

# provider, model, unit -> providers.<provider>.models.<model>.<unit> in rates.json.
# `pattern` has one capture group for the number, in the same unit and scale as
# rates.json (per unit_scale). `url` overrides sources.<provider> when set.
CHECKS = [
    {"provider": "anthropic", "model": "claude-opus-5", "unit": "input_tokens",
     "pattern": r"Claude Opus 5\b.{0,200}?\$([0-9.]+)\s*/\s*MTok"},
    {"provider": "anthropic", "model": "claude-sonnet-5", "unit": "input_tokens",
     "pattern": r"Claude Sonnet 5\b.{0,200}?\$([0-9.]+)\s*/\s*MTok"},
    {"provider": "anthropic", "model": "claude-haiku-4-5", "unit": "input_tokens",
     "pattern": r"Claude Haiku 4\.5\b.{0,200}?\$([0-9.]+)\s*/\s*MTok"},
    {"provider": "polly", "model": "neural", "unit": "characters",
     "pattern": r"Neural[^$]{0,120}\$([0-9.]+)\s*per 1 million characters"},
    {"provider": "polly", "model": "standard", "unit": "characters",
     "pattern": r"Standard[^$]{0,120}\$([0-9.]+)\s*per 1 million characters"},
    {"provider": "polly", "model": "generative", "unit": "characters",
     "pattern": r"Generative[^$]{0,120}\$([0-9.]+)\s*per 1 million characters"},
    {"provider": "gemini", "model": "gemini-3.1-flash-image", "unit": "images",
     "pattern": r"gemini-3\.1-flash-image.{0,400}?\$([0-9.]+)\s*per image"},
]

# Not scraped, listed so the report says so instead of staying silent.
MANUAL = {
    "elevenlabs": "credits at the plan rate; check against the plan you pay for",
    "higgsfield": "no rate in rates.json yet; its pricing page is likely JavaScript-rendered",
}


def fetch(url, cache):
    """Page text with tags stripped. A failed fetch is cached too, so a page
    shared by several checks is only tried once."""
    if url not in cache:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                html = resp.read().decode("utf-8", errors="replace")
            text = re.sub(r"<[^>]+>", " ", html)
            cache[url] = re.sub(r"\s+", " ", text)
        except Exception as e:
            cache[url] = e
    if isinstance(cache[url], Exception):
        raise cache[url]
    return cache[url]


def current_rate(rates, c):
    try:
        return rates["providers"][c["provider"]]["models"][c["model"]][c["unit"]]
    except (KeyError, TypeError):
        return None


def label(c):
    return f'{c["provider"]}.{c["model"]}.{c["unit"]}'


def run_checks(rates, get_text):
    """Return (results, changes). get_text(url) -> page text, or raises."""
    results, changes = [], []
    for c in CHECKS:
        url = c.get("url") or rates.get("sources", {}).get(c["provider"])
        if not url:
            results.append(("no source", label(c), "add it to sources in rates.json"))
            continue
        current = current_rate(rates, c)
        if current is None:
            results.append(("no rate", label(c), "not in rates.json"))
            continue
        try:
            text = get_text(url)
        except Exception as e:  # network, HTTP, decode: report, don't stop
            results.append(("error", label(c), f"could not fetch {url} ({e})"))
            continue
        m = re.search(c["pattern"], text, re.IGNORECASE | re.DOTALL)
        if not m:
            results.append(("not found", label(c), f"pattern missed; check {url}"))
            continue
        found = float(m.group(1))
        if abs(found - current) < 1e-9:
            results.append(("ok", label(c), str(found)))
        else:
            results.append(("changed", label(c), f"rates.json={current} page={found}"))
            changes.append((c, found))
    return results, changes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true",
                    help="confirm and write changes, then update rates_verified")
    args = ap.parse_args(argv)

    rates = json.loads(RATES_PATH.read_text())
    cache = {}
    results, changes = run_checks(rates, lambda url: fetch(url, cache))
    for status, name, detail in results:
        print(f"[{status}]".ljust(12) + f"{name}: {detail}")
    for provider, why in MANUAL.items():
        print("[manual]".ljust(12) + f"{provider}: {why}")
    print(f"rates_verified: {rates.get('rates_verified')}")

    if not args.apply:
        return 1 if changes else 0

    applied = 0
    for c, found in changes:
        if input(f"Apply {label(c)} = {found}? [y/N] ").strip().lower() == "y":
            rates["providers"][c["provider"]]["models"][c["model"]][c["unit"]] = found
            applied += 1
    unresolved = sum(1 for r in results if r[0] != "ok") - applied
    prompt = (f"Set rates_verified to {date.today().isoformat()}"
              f"{' (some checks did not pass)' if unresolved else ''}? [y/N] ")
    if input(prompt).strip().lower() == "y":
        rates["rates_verified"] = date.today().isoformat()
        applied += 1
    if applied:
        RATES_PATH.write_text(json.dumps(rates, indent=2) + "\n")
        print("rates.json updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
