"""Records the raw CSV's SHA-256, size, shape and date range in configs/raw_manifest.json.

The raw file cannot be regenerated, so the manifest is written once and later runs refuse to
overwrite it unless --force is given. A forced rewrite must state a reason; the replaced entry
is kept under "previous_versions" so the history of the raw data stays on record.

Usage:
    python src/make_manifest.py
    python src/make_manifest.py --force --reason "why the raw file was replaced"
"""

import argparse
import json
import sys

from data import COLUMNS, MANIFEST, RAW_CSV, ROOT, SNAPSHOT, read_text_table, sha256

DESCRIPTION = ("Posts from the public Facebook page of STI College Legazpi, collected by "
               "automated in-browser extraction (page month filter, accessibility labels). "
               "First collection 2026-11-28 and 2026-11-29; re-collected in full on 2026-11-29 "
               "after the first collection was found incomplete in six months.")
ENTRY_FIELDS = ["file", "sha256", "size_bytes", "rows", "first_posted_at", "last_posted_at"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="replace an existing manifest")
    parser.add_argument("--reason", help="why the raw file was replaced (required with --force)")
    args = parser.parse_args()

    previous = []
    if MANIFEST.exists():
        if not args.force:
            print(f"{MANIFEST.name} already exists; the raw file should not change. "
                  "Use --force --reason \"...\" to rewrite it.")
            sys.exit(1)
        if not args.reason:
            print("--force requires --reason, recorded with the replaced entry.")
            sys.exit(1)
        old = json.loads(MANIFEST.read_text(encoding="utf-8"))
        previous = old.get("previous_versions", [])
        if old["sha256"] != sha256(RAW_CSV):
            previous.append({**{k: old[k] for k in ENTRY_FIELDS}, "replaced_because": args.reason})

    table = read_text_table()
    if list(table.columns) != COLUMNS:
        raise ValueError(f"unexpected columns: {list(table.columns)}")
    manifest = {
        "description": DESCRIPTION,
        "file": RAW_CSV.relative_to(ROOT).as_posix(),
        "sha256": sha256(RAW_CSV),
        "size_bytes": RAW_CSV.stat().st_size,
        "rows": len(table),
        "columns": COLUMNS,
        "first_posted_at": min(table["posted_at"]),
        "last_posted_at": max(table["posted_at"]),
        "engagement_snapshot": SNAPSHOT.date().isoformat(),
        "previous_versions": previous,
    }

    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {MANIFEST.relative_to(ROOT).as_posix()}: {manifest['rows']:,} rows, "
          f"{manifest['first_posted_at']} to {manifest['last_posted_at']}, "
          f"SHA-256 {manifest['sha256'][:12]}...; {len(previous)} previous version(s) on record")


if __name__ == "__main__":
    main()
