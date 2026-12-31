"""Verify and update the SHA-256 baseline for the cumulative working copy."""
from __future__ import annotations

from argparse import ArgumentParser
import datetime as dt
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from pe_where import game as game_folder, recorded


BASELINE_REL = Path("analysis/working_copy_sha256_baseline.json")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def file_sha256(path: Path) -> tuple[int, str]:
    """Return (byte_size, sha256_hex) for a regular file."""
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            h.update(chunk)
    return size, h.hexdigest()


def verify_working_copy_baseline(workspace: Path, target: Path, baseline_path: Path | None = None) -> dict:
    """Verify all files in working_copy_sha256_baseline.json against target."""
    bp = baseline_path or (Path(workspace) / BASELINE_REL)
    if not bp.is_file():
        raise ValueError(f"Missing working-copy SHA-256 baseline: {bp}")
    data = json.loads(bp.read_text(encoding="utf-8"))
    entries = data.get("files", [])
    if not entries:
        raise ValueError("Working-copy SHA-256 baseline has no file entries")
    target_root = Path(target).resolve()
    def check(item):
        rel = item["rel_path"]
        expected = item["sha256"]
        if not SHA256_RE.fullmatch(expected):
            raise ValueError(f"Invalid SHA-256 digest in baseline for {rel}: {expected}")
        fp = (target_root / rel).resolve()
        if not fp.is_relative_to(target_root):
            raise ValueError(f"Baseline path escapes target root: {rel}")
        if not fp.is_file():
            raise ValueError(f"Missing baseline file in working copy: {rel}")
        _, actual = file_sha256(fp)
        if actual != expected:
            raise ValueError(f"Working-copy SHA-256 mismatch for {rel}: expected {expected}, got {actual}")
        return 1
    with ThreadPoolExecutor(6) as readers:  # several files at a time; the first wrong one stops it
        verified = sum(readers.map(check, entries))
    return {
        "verified": verified,
        "total": len(entries),
        "baseline_path": str(bp),
        "target": str(target_root),
    }


def update_working_copy_baseline(
    workspace: Path,
    target: Path,
    manifest_sha256: str,
    rel_paths: list[str],
    baseline_path: Path | None = None,
) -> dict:
    """Update working_copy_sha256_baseline.json after a verified apply or rollback."""
    bp = baseline_path or (Path(workspace) / BASELINE_REL)
    target_root = Path(target).resolve()
    existing = {}
    if bp.is_file():
        prev = json.loads(bp.read_text(encoding="utf-8"))
        existing = {e["rel_path"]: e for e in prev.get("files", [])}
    for rel in rel_paths:
        fp = (target_root / rel).resolve()
        if not fp.is_relative_to(target_root):
            raise ValueError(f"Updated path escapes target root: {rel}")
        if fp.is_file():
            size, digest = file_sha256(fp)
            existing[rel] = {
                "rel_path": rel,
                "size_bytes": size,
                "sha256": digest,
                "receipt_value": "verified",
            }
        else:
            existing.pop(rel, None)
    ordered = [existing[k] for k in sorted(existing)]
    updated = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "working_game_root": recorded(workspace, target_root),
        "active_manifest_sha256": manifest_sha256,
        "total_receipt_files": len(ordered),
        "hashed_files": len(ordered),
        "missing_files": [],
        "legacy_prototype_sentinels": 0,
        "files": ordered,
    }
    bp.write_text(json.dumps(updated, indent=2), encoding="utf-8")
    return {"hashed_files": len(ordered), "baseline_path": str(bp)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--target", type=Path, default=None)
    args = parser.parse_args()
    ws = args.workspace.resolve()
    tgt = (args.target or (game_folder(ws))).resolve()
    result = verify_working_copy_baseline(ws, tgt)
    print(json.dumps(result, indent=2))
