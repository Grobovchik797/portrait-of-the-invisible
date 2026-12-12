#!/usr/bin/env python3
"""Apply exact, line-scoped gallery patches; dry-run by default.
Usage: python tools/patch_gallery.py gallery.html patch.json [--write]
Patch JSON: {"base_blob":"<Git blob SHA-1>","edits":[{"line":14,"old":"...","new":"..."}]}
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def patch(data, spec):
    if blob_sha(data) != spec["base_blob"]:
        raise ValueError("base blob mismatch")
    lines = data.splitlines(keepends=True)
    if len(lines) != 20:
        raise ValueError("unexpected gallery layout: expected 20 lines")
    original = lines.copy()
    edits = spec["edits"]
    if not isinstance(edits, list) or not edits:
        raise ValueError("empty or invalid edits")
    seen = set()
    for edit in edits:
        number = edit["line"]
        if type(number) is not int or not 5 <= number <= 19:
            raise ValueError("only code lines 5–19 can be patched")
        old, new = edit["old"].encode("utf-8"), edit["new"].encode("utf-8")
        if not old or old == new or any(c in old or c in new for c in (b"\n", b"\r")):
            raise ValueError("invalid edit: exact nonempty anchor and single-line replacement required")
        if number in seen:
            raise ValueError("one edit per original line; combine edits explicitly")
        seen.add(number)
        line = lines[number - 1]
        first = line.find(old)
        if first < 0 or line.find(old, first + 1) >= 0:
            raise ValueError(f"line {number}: anchor must occur exactly once")
        lines[number - 1] = line.replace(old, new, 1)
    if any(lines[i] != original[i] for i in range(len(lines)) if i + 1 not in seen):
        raise ValueError("unplanned line changed")
    result = b"".join(lines)
    if len(result.splitlines(keepends=True)) != 20:
        raise ValueError("line count changed")
    report = {"before_blob": blob_sha(data), "after_blob": blob_sha(result),
              "changed_lines": sorted(seen), "protected_line4_sha256": hashlib.sha256(lines[3]).hexdigest(),
              "before_bytes": len(data), "after_bytes": len(result)}
    return result, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gallery", type=Path)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = args.gallery
    if path.name != "gallery.html" or path.is_symlink():
        parser.error("expected a regular gallery.html file")
    try:
        data = path.read_bytes()
        result, report = patch(data, json.loads(args.spec.read_text(encoding="utf-8")))
        if args.write:
            if path.read_bytes() != data:
                raise ValueError("file changed during patch")
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                    tmp = Path(f.name)
                    f.write(result)
                os.chmod(tmp, path.stat().st_mode & 0o777)
                os.replace(tmp, path)
            finally:
                if tmp is not None and tmp.exists():
                    tmp.unlink()
        print(json.dumps({**report, "written": args.write}, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f"patch rejected: {exc}\n")


if __name__ == "__main__":
    main()
