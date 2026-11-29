"""Records a raw CSV's SHA-256, size, shape and date range in its manifest.

Two raw files are tracked: the post file (configs/raw_manifest.json) and the media file
(configs/media_manifest.json, with --media). The raw files cannot be regenerated, so each
manifest is written once and later runs refuse to overwrite it unless --force is given. A forced
rewrite must state a reason; the replaced entry is kept under "previous_versions" so the history
of the raw data stays on record.

Usage:
    python src/make_manifest.py [--media]
    python src/make_manifest.py [--media] --force --reason "why the raw file was replaced"
"""

import argparse
import json
import sys

from data import (COLUMNS, MANIFEST, MEDIA_COLUMNS, MEDIA_CSV, MEDIA_MANIFEST, RAW_CSV, ROOT,
                  SNAPSHOT, read_text_table, sha256)

DATASETS = {
    "posts": {
        "path": RAW_CSV, "manifest": MANIFEST, "columns": COLUMNS,
        "description": "Posts from the public Facebook page of STI College Legazpi, collected by "
                       "automated in-browser extraction (page month filter, accessibility "
                       "labels). First collection 2026-11-28 and 2026-11-29; re-collected in full "
                       "on 2026-11-29 after the first collection was found incomplete in six "
                       "months.",
        "extra": {"engagement_snapshot": SNAPSHOT.date().isoformat()},
    },
    "media": {
        "path": MEDIA_CSV, "manifest": MEDIA_MANIFEST, "columns": MEDIA_COLUMNS,
        "description": "Media of each post (image presence, image count, single image or album, "
                       "video), collected on 2026-11-30 by automated in-browser extraction because "
                       "the post file records single images as zero photos. One row per post, "
                       "matched to the post file by posting time.",
        "extra": {"collected": "2026-11-30"},
    },
}
ENTRY_FIELDS = ["file", "sha256", "size_bytes", "rows", "first_posted_at", "last_posted_at"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--media", action="store_true", help="the media file instead of the post file")
    parser.add_argument("--force", action="store_true", help="replace an existing manifest")
    parser.add_argument("--reason", help="why the raw file was replaced (required with --force)")
    args = parser.parse_args()
    dataset = DATASETS["media" if args.media else "posts"]
    path, manifest_path = dataset["path"], dataset["manifest"]

    previous = []
    if manifest_path.exists():
        if not args.force:
            print(f"{manifest_path.name} already exists; the raw file should not change. "
                  "Use --force --reason \"...\" to rewrite it.")
            sys.exit(1)
        if not args.reason:
            print("--force requires --reason, recorded with the replaced entry.")
            sys.exit(1)
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        previous = old.get("previous_versions", [])
        if old["sha256"] != sha256(path):
            previous.append({**{k: old[k] for k in ENTRY_FIELDS}, "replaced_because": args.reason})

    table = read_text_table(path)
    if list(table.columns) != dataset["columns"]:
        raise ValueError(f"unexpected columns: {list(table.columns)}")
    manifest = {
        "description": dataset["description"],
        "file": path.relative_to(ROOT).as_posix(),
        "sha256": sha256(path),
        "size_bytes": path.stat().st_size,
        "rows": len(table),
        "columns": dataset["columns"],
        "first_posted_at": min(table["posted_at"]),
        "last_posted_at": max(table["posted_at"]),
        **dataset["extra"],
        "previous_versions": previous,
    }

    manifest_path.parent.mkdir(exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {manifest_path.relative_to(ROOT).as_posix()}: {manifest['rows']:,} rows, "
          f"{manifest['first_posted_at']} to {manifest['last_posted_at']}, "
          f"SHA-256 {manifest['sha256'][:12]}...; {len(previous)} previous version(s) on record")


if __name__ == "__main__":
    main()
