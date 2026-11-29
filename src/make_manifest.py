"""Records the raw CSV's SHA-256, size, shape and date range in configs/raw_manifest.json.

The raw file cannot be regenerated, so the manifest is written once and later runs refuse to
overwrite it unless --force is given.

Usage:
    python src/make_manifest.py [--force]
"""

import json
import sys

from data import COLUMNS, MANIFEST, RAW_CSV, ROOT, SNAPSHOT, read_text_table, sha256


def main():
    if MANIFEST.exists() and "--force" not in sys.argv:
        print(f"{MANIFEST.name} already exists; the raw file should not change. "
              "Use --force to rewrite it.")
        sys.exit(1)

    table = read_text_table()
    manifest = {
        "description": "Posts from the public Facebook page of STI College Legazpi, collected "
                       "by automated in-browser extraction (page month filter, accessibility "
                       "labels) on 2026-11-28 and 2026-11-29.",
        "file": RAW_CSV.relative_to(ROOT).as_posix(),
        "sha256": sha256(RAW_CSV),
        "size_bytes": RAW_CSV.stat().st_size,
        "rows": len(table),
        "columns": COLUMNS,
        "first_posted_at": min(table["posted_at"]),
        "last_posted_at": max(table["posted_at"]),
        "engagement_snapshot": SNAPSHOT.date().isoformat(),
    }
    if list(table.columns) != COLUMNS:
        raise ValueError(f"unexpected columns: {list(table.columns)}")

    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {MANIFEST.relative_to(ROOT).as_posix()}: {manifest['rows']:,} rows, "
          f"{manifest['first_posted_at']} to {manifest['last_posted_at']}, "
          f"SHA-256 {manifest['sha256'][:12]}...")


if __name__ == "__main__":
    main()
