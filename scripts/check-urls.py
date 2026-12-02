#!/usr/bin/env python3
"""
diamo URL Preservation Regression Test
=======================================
Ensures that every URL present on `main` still exists in the current build,
with the correct trailing-slash convention and no unexpected additions.

Usage:
  # 1. Build the branch you want to test:
  #    npm run build
  #
  # 2. Run this script from the project root:
  #    python3 scripts/check-urls.py
  #
  # Exit code 0 = all checks passed.
  # Exit code 1 = one or more checks failed (safe to block CI/merge).

The BASELINE list below is the authoritative set of URLs derived from
`main` on 2026-11-16. Update it only after an explicit Founder approval
of a URL change, documenting the reason in the comment next to the entry.
"""

import os
import sys
import re

# ---------------------------------------------------------------------------
# BASELINE — URLs that MUST exist in every future build.
# Format: path relative to dist/, with trailing slash where applicable.
# DO NOT modify without explicit Founder approval.
# ---------------------------------------------------------------------------
BASELINE_SLUGS = [
    "/",
    "/agb/",
    "/ausdauersport/",
    "/blog/standard-fitness-apps-vs-zyklus/",
    "/blog/wearables-und-zyklus/",
    "/datenschutz/",
    "/dein-zyklus-ist-kein-trainingsplan/",
    "/disclaimer/",
    "/en/blog/standard-fitness-apps-vs-cycle/",
    "/en/blog/wearables-and-cycle/",
    "/en/muscle-is-more-than-a-look/",
    "/en/your-cycle-isnt-your-training-schedule/",
    "/impressum/",
    "/krafttraining/",
    "/ueber-uns/",
]

BASELINE_SITEMAP_URLS = [
    "https://diamo.club/",
    "https://diamo.club/agb/",
    "https://diamo.club/ausdauersport/",
    "https://diamo.club/blog/standard-fitness-apps-vs-zyklus/",
    "https://diamo.club/blog/wearables-und-zyklus/",
    "https://diamo.club/datenschutz/",
    "https://diamo.club/dein-zyklus-ist-kein-trainingsplan/",
    "https://diamo.club/disclaimer/",
    "https://diamo.club/en/blog/standard-fitness-apps-vs-cycle/",
    "https://diamo.club/en/blog/wearables-and-cycle/",
    "https://diamo.club/en/muscle-is-more-than-a-look/",
    "https://diamo.club/en/your-cycle-isnt-your-training-schedule/",
    "https://diamo.club/impressum/",
    "https://diamo.club/krafttraining/",
    "https://diamo.club/ueber-uns/",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_dist_slugs(dist_dir: str) -> list[str]:
    """Walk dist/ and return all URL slugs (path relative to dist)."""
    slugs = []
    for root, dirs, files in os.walk(dist_dir):
        if "index.html" in files:
            rel = os.path.relpath(root, dist_dir)
            slug = "/" if rel == "." else f"/{rel}/"
            # Normalise OS path separators
            slug = slug.replace(os.sep, "/")
            slugs.append(slug)
    return sorted(slugs)


def find_sitemap_urls(dist_dir: str) -> list[str]:
    """Extract all <loc> URLs from sitemap-0.xml (or sitemap.xml)."""
    for name in ("sitemap-0.xml", "sitemap.xml"):
        path = os.path.join(dist_dir, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            return sorted(re.findall(r"<loc>([^<]+)</loc>", content))
    return []


def check_canonicals(dist_dir: str, slugs: list[str]) -> list[str]:
    """
    For each built page, verify that the canonical href matches the expected
    production URL (https://diamo.club + slug).
    Returns a list of error messages (empty = all good).
    """
    errors = []
    for slug in slugs:
        if slug == "/":
            html_path = os.path.join(dist_dir, "index.html")
            expected_canon = "https://diamo.club/"
        else:
            html_path = os.path.join(dist_dir, slug.lstrip("/"), "index.html")
            expected_canon = f"https://diamo.club{slug}"
        if not os.path.exists(html_path):
            errors.append(f"  MISSING HTML: {html_path}")
            continue
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
        canons = re.findall(r'rel="canonical"\s+href="([^"]+)"', html)
        if not canons:
            errors.append(f"  NO CANONICAL: {slug}")
        else:
            actual = canons[0]
            if actual != expected_canon:
                errors.append(
                    f"  WRONG CANONICAL on {slug}:\n"
                    f"    expected: {expected_canon}\n"
                    f"    actual:   {actual}"
                )
    return errors


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    dist_dir = os.path.join(os.path.dirname(__file__), "..", "dist")
    dist_dir = os.path.normpath(dist_dir)

    if not os.path.isdir(dist_dir):
        print(f"❌  dist/ directory not found at {dist_dir}")
        print("    Run `npm run build` before this script.")
        return 1

    print("=" * 60)
    print("diamo URL Preservation Regression Test")
    print("=" * 60)

    failures = []
    warnings = []

    # ------------------------------------------------------------------
    # 1. Slug presence: every baseline slug must exist in dist/
    # ------------------------------------------------------------------
    print("\n[1/4] Checking baseline slugs …")
    actual_slugs = find_dist_slugs(dist_dir)

    missing = [s for s in BASELINE_SLUGS if s not in actual_slugs]
    added   = [s for s in actual_slugs if s not in BASELINE_SLUGS]

    if missing:
        failures.append("Missing URLs (were present on main):")
        for s in missing:
            failures.append(f"  ❌  {s}")
    else:
        print(f"  ✅  All {len(BASELINE_SLUGS)} baseline slugs present")

    if added:
        warnings.append("New URLs not in baseline (review before deploy):")
        for s in added:
            warnings.append(f"  ⚠️   {s}")
    else:
        print(f"  ✅  No unexpected new slugs")

    # ------------------------------------------------------------------
    # 2. Sitemap: every baseline sitemap URL must appear in sitemap
    # ------------------------------------------------------------------
    print("\n[2/4] Checking sitemap …")
    actual_sitemap = find_sitemap_urls(dist_dir)

    if not actual_sitemap:
        warnings.append("⚠️  No sitemap found in dist/ — skipping sitemap check")
    else:
        sitemap_missing = [u for u in BASELINE_SITEMAP_URLS if u not in actual_sitemap]
        sitemap_added   = [u for u in actual_sitemap if u not in BASELINE_SITEMAP_URLS]

        if sitemap_missing:
            failures.append("Sitemap: missing URLs vs baseline:")
            for u in sitemap_missing:
                failures.append(f"  ❌  {u}")
        else:
            print(f"  ✅  All {len(BASELINE_SITEMAP_URLS)} baseline URLs in sitemap")

        if sitemap_added:
            warnings.append("Sitemap: new URLs not in baseline:")
            for u in sitemap_added:
                warnings.append(f"  ⚠️   {u}")

    # ------------------------------------------------------------------
    # 3. Canonical correctness for all built pages
    # ------------------------------------------------------------------
    print("\n[3/4] Checking canonicals …")
    canon_errors = check_canonicals(dist_dir, actual_slugs)
    if canon_errors:
        failures.append("Canonical errors:")
        failures.extend(canon_errors)
    else:
        print(f"  ✅  All {len(actual_slugs)} canonicals point to correct production URLs")

    # ------------------------------------------------------------------
    # 4. Local file existence (simulates HTTP 200 from static hosting)
    # ------------------------------------------------------------------
    print("\n[4/4] Checking static file existence (HTTP-200 proxy) …")
    file_missing = []
    for slug in BASELINE_SLUGS:
        if slug == "/":
            path = os.path.join(dist_dir, "index.html")
        else:
            path = os.path.join(dist_dir, slug.lstrip("/"), "index.html")
        if not os.path.isfile(path):
            file_missing.append(f"  ❌  {slug}  →  {path}")

    if file_missing:
        failures.append("Static files missing (would 404 on deploy):")
        failures.extend(file_missing)
    else:
        print(f"  ✅  All {len(BASELINE_SLUGS)} baseline pages have index.html")

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)

    if warnings:
        print("\n⚠️  WARNINGS (review before merge/deploy):")
        for w in warnings:
            print(w)

    if failures:
        print("\n❌  FAILURES — DO NOT MERGE OR DEPLOY:")
        for f in failures:
            print(f)
        print("\nResult: FAIL\n")
        return 1
    else:
        print("\n✅  ALL URL PRESERVATION CHECKS PASSED")
        print("    Safe to proceed to Founder review for merge/deploy.\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
