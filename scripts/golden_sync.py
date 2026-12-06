#!/usr/bin/env python3
"""Normalize a freshly built golden bundle and sync it into (or check it against)
the committed copy under examples/golden-runs/.

Golden bundles are committed fixtures, so they must not depend on where or when
they were built:

- absolute paths become packet-relative (or repo-relative) paths
- run timestamps become a fixed placeholder
- a placeholder PNG whose pixels match the committed one keeps the committed
  bytes (zlib output differs between Python builds), and the hashes in the
  manifests are rewritten to match
- staleness is judged on decoded pixels: a manifest hash field that describes a
  PNG in the bundle (image_sha256/image_path, sha256/path) is compared as the
  hash of that PNG's decoded pixels, never as raw file-byte hashes, so encoder
  differences between machines are not reported as stale; likewise an export
  render_mode that only says whether Pillow was installed

Usage:
  golden_sync.py --staging DIR --dest DIR --repo-root DIR [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, Optional

TEXT_SUFFIXES = {".json", ".md", ".txt", ".html"}
FIXED_COMPACT = "20000101T000000Z"
FIXED_ISO = "2000-01-01T00:00:00Z"
COMPACT_TS = re.compile(r"\b\d{8}T\d{6}Z\b")
ISO_TS = re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)")


def png_pixels(data: bytes) -> Optional[bytes]:
    """Fully decoded pixels (unfiltered scanlines) for 8-bit non-interlaced PNGs.

    Two encoders can write the same image with different scanline filters and
    zlib settings, so compare pixels, not bytes. Returns None when unsupported.
    """
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, header = 8, b"", b""
    while pos + 8 <= len(data):
        length, tag = struct.unpack(">I4s", data[pos : pos + 8])
        payload = data[pos + 8 : pos + 8 + length]
        if tag == b"IHDR":
            header = payload
        elif tag == b"IDAT":
            idat += payload
        pos += 12 + length
    if len(header) != 13:
        return None
    width, height, depth, color_type, _c, _f, interlace = struct.unpack(">IIBBBBB", header)
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color_type)
    if depth != 8 or interlace != 0 or channels is None:
        return None
    try:
        raw = zlib.decompress(idat)
    except zlib.error:
        return None
    bpp, stride = channels, width * channels
    if len(raw) != height * (stride + 1):
        return None
    out = bytearray()
    prev = bytearray(stride)
    for row in range(height):
        ftype = raw[row * (stride + 1)]
        line = bytearray(raw[row * (stride + 1) + 1 : (row + 1) * (stride + 1)])
        # Fast paths for flat rows (solid placeholders): no per-byte loop.
        if ftype == 0:
            out += line
            prev = line
            continue
        if ftype == 1 and line.count(0, bpp) == stride - bpp:
            line = bytearray(bytes(line[:bpp]) * width)
            out += line
            prev = line
            continue
        if ftype == 2 and line.count(0) == stride:
            line = bytearray(prev)
            out += line
            continue
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if ftype == 1:
                line[i] = (line[i] + a) & 0xFF
            elif ftype == 2:
                line[i] = (line[i] + b) & 0xFF
            elif ftype == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
            elif ftype != 0:
                return None
        out += line
        prev = line
    return struct.pack(">IIB", width, height, color_type) + bytes(out)


# Export render modes that write the source pixels unchanged. Which one appears
# depends only on whether Pillow is installed on the building machine; the
# output files themselves are compared by pixels.
SAME_PIXELS_RENDER_MODES = {"copy:pil_unavailable", "render:passthrough-dimensions"}

# (hash key, path key) pairs whose hash describes the file at the path.
HASH_PATH_KEYS = (("image_sha256", "image_path"), ("sha256", "path"))


def pixel_digest(data: bytes) -> str:
    """Encoder-independent digest of an image: hash of decoded pixels when the
    PNG is decodable, else of the raw bytes."""
    px = png_pixels(data)
    if px is not None:
        return "pixels:" + hashlib.sha256(px).hexdigest()
    return "bytes:" + hashlib.sha256(data).hexdigest()


def canonical(rel: Path, data: bytes, read_file: Callable[[Path], Optional[bytes]]) -> bytes:
    """Comparison form of a bundle file. JSON hash fields that describe a PNG in
    the same bundle are replaced by that PNG's pixel digest. Everything else is
    compared byte for byte."""
    if rel.suffix.lower() != ".json":
        return data
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return data
    cache: Dict[str, Optional[str]] = {}

    def digest_for(path: str) -> Optional[str]:
        if path not in cache:
            blob = read_file(Path(path)) if path.lower().endswith(".png") and not path.startswith("/") else None
            cache[path] = pixel_digest(blob) if blob is not None else None
        return cache[path]

    def walk(node: Any) -> Any:
        if isinstance(node, list):
            return [walk(v) for v in node]
        if not isinstance(node, dict):
            return node
        out = {k: walk(v) for k, v in node.items()}
        if out.get("render_mode") in SAME_PIXELS_RENDER_MODES:
            out["render_mode"] = "same-pixels"
        for hash_key, path_key in HASH_PATH_KEYS:
            path = node.get(path_key)
            if isinstance(node.get(hash_key), str) and isinstance(path, str):
                digest = digest_for(path)
                if digest is not None:
                    out[hash_key] = digest
        return out

    return json.dumps(walk(doc), sort_keys=True).encode("utf-8")


def normalize_text(text: str, staging: Path, repo_root: Path) -> str:
    for base, repl in ((staging, ""), (repo_root, "")):
        text = text.replace(str(base) + "/", repl)
        text = text.replace(str(base), "." if repl == "" else repl)
    text = COMPACT_TS.sub(FIXED_COMPACT, text)
    text = ISO_TS.sub(FIXED_ISO, text)
    return text


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--staging", required=True)
    p.add_argument("--dest", required=True)
    p.add_argument("--repo-root", required=True)
    p.add_argument("--check", action="store_true", help="Compare only; exit 1 if dest is stale")
    args = p.parse_args()

    staging = Path(args.staging).resolve()
    dest = Path(args.dest).resolve()
    repo_root = Path(args.repo_root).resolve()

    staged_files = sorted(f for f in staging.rglob("*") if f.is_file() and "__pycache__" not in f.parts)

    # 1) Binary files first: keep committed bytes when pixels match.
    hash_map: Dict[str, str] = {}
    outputs: Dict[Path, bytes] = {}
    for f in staged_files:
        rel = f.relative_to(staging)
        if f.suffix.lower() in TEXT_SUFFIXES:
            continue
        new = f.read_bytes()
        existing = dest / rel
        if existing.exists():
            old = existing.read_bytes()
            old_px = png_pixels(old) if old != new and f.suffix.lower() == ".png" else None
            if old_px is not None and old_px == png_pixels(new):
                hash_map[hashlib.sha256(new).hexdigest()] = hashlib.sha256(old).hexdigest()
                new = old
        outputs[rel] = new

    # 2) Text files: normalize paths/timestamps and remap hashes of kept PNGs.
    for f in staged_files:
        rel = f.relative_to(staging)
        if f.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = normalize_text(f.read_text(encoding="utf-8"), staging, repo_root)
        for new_hash, old_hash in hash_map.items():
            text = text.replace(new_hash, old_hash)
        outputs[rel] = text.encode("utf-8")

    existing_files = {
        f.relative_to(dest) for f in dest.rglob("*") if f.is_file() and "__pycache__" not in f.parts
    } if dest.exists() else set()

    def read_staged(rel: Path) -> Optional[bytes]:
        return outputs.get(rel)

    def read_dest(rel: Path) -> Optional[bytes]:
        target = dest / rel
        return target.read_bytes() if target.is_file() else None

    def is_changed(rel: Path, data: bytes) -> bool:
        old = read_dest(rel)
        if old is None:
            return True
        if old == data:
            return False
        if rel.suffix.lower() == ".png":
            return pixel_digest(old) != pixel_digest(data)
        return canonical(rel, old, read_dest) != canonical(rel, data, read_staged)

    changed = [rel for rel, data in outputs.items() if is_changed(rel, data)]
    removed = sorted(existing_files - set(outputs))

    if args.check:
        if changed or removed:
            name = dest.name
            for rel in sorted(changed)[:20]:
                print(f"stale: {name}/{rel}")
            for rel in removed[:20]:
                print(f"extra: {name}/{rel}")
            return 1
        return 0

    for rel in changed:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(outputs[rel])
    for rel in removed:
        (dest / rel).unlink()
    print(f"{dest.name}: {len(changed)} updated, {len(removed)} removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
