"""Check the complete inventory of the directory containing this script."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = "MANIFEST.json"


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key}")
        result[key] = value
    return result


def check():
    data = json.loads((ROOT / INDEX).read_text(), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or data.keys() != {"files"}:
        raise ValueError("unknown manifest format")
    rows = data["files"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty or invalid fingerprint table")
    by_path = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"path", "bytes", "sha256"}:
            raise ValueError("unregistered inventory fields")
        name = row["path"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", name):
            raise ValueError("invalid relative path")
        if any(part in {".", ".."} for part in name.split("/")) or name == INDEX:
            raise ValueError(f"invalid inventory member {name}")
        if name in by_path:
            raise ValueError(f"duplicate inventory member {name}")
        if type(row["bytes"]) is not int or row["bytes"] <= 0:
            raise ValueError(f"invalid size for {name}")
        if not isinstance(row["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
            raise ValueError(f"invalid fingerprint for {name}")
        by_path[name] = row
    actual = set()
    for path in ROOT.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"unexpected file type {path.name}")
        if path.is_file() and path != ROOT / INDEX:
            actual.add(path.relative_to(ROOT).as_posix())
    if actual != by_path.keys():
        raise ValueError(f"unregistered or absent paths {sorted(actual ^ by_path.keys())}")
    for name in sorted(actual):
        raw = (ROOT / name).read_bytes()
        if len(raw) != by_path[name]["bytes"] or hashlib.sha256(raw).hexdigest() != by_path[name]["sha256"]:
            raise ValueError(f"byte length or SHA-256 mismatch for {name}")
    print(f"verified {len(actual)} files")


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError) as error:
        sys.exit(f"inventory check failed: {error}")
