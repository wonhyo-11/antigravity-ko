"""Minimal asar extract/pack (no external dependencies).

usage:
  python asar_tool.py extract <app.asar> <out_dir>
  python asar_tool.py pack <src_dir> <orig_app.asar> <out.asar>

pack keeps the original header layout (including entries marked "unpacked",
which live in app.asar.unpacked) and adds any new files found in src_dir.
"""
import hashlib
import json
import os
import struct
import sys

BLOCK = 4 * 1024 * 1024


def read_header(path):
    with open(path, "rb") as f:
        head = f.read(16)
        _, pickle_size, _, json_len = struct.unpack("<IIII", head)
        hdr = json.loads(f.read(json_len))
    base = 8 + pickle_size
    return hdr, base


def walk(node, prefix=""):
    for name, ent in node.get("files", {}).items():
        p = f"{prefix}/{name}" if prefix else name
        if "files" in ent:
            yield p, ent, True
            yield from walk(ent, p)
        else:
            yield p, ent, False


def extract(asar, out):
    hdr, base = read_header(asar)
    with open(asar, "rb") as f:
        for p, ent, is_dir in walk(hdr):
            dst = os.path.join(out, *p.split("/"))
            if is_dir:
                os.makedirs(dst, exist_ok=True)
                continue
            if ent.get("unpacked") or "link" in ent:
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            f.seek(base + int(ent["offset"]))
            with open(dst, "wb") as o:
                o.write(f.read(ent["size"]))
    print("extracted to", out)


def integrity(data):
    blocks = [hashlib.sha256(data[i:i + BLOCK]).hexdigest() for i in range(0, max(len(data), 1), BLOCK)]
    return {"algorithm": "SHA256", "hash": hashlib.sha256(data).hexdigest(),
            "blockSize": BLOCK, "blocks": blocks}


def add_new_files(node, src_dir, rel=""):
    """Add files present in src_dir but missing from the header."""
    here = os.path.join(src_dir, *rel.split("/")) if rel else src_dir
    for name in sorted(os.listdir(here)):
        full = os.path.join(here, name)
        files = node.setdefault("files", {})
        r = f"{rel}/{name}" if rel else name
        if os.path.isdir(full):
            ent = files.setdefault(name, {"files": {}})
            if "files" in ent:
                add_new_files(ent, src_dir, r)
        elif name not in files:
            files[name] = {"size": 0, "offset": "0"}


def pack(src, orig, out):
    hdr, _ = read_header(orig)
    add_new_files(hdr, src)
    chunks = []
    offset = 0
    for p, ent, is_dir in walk(hdr):
        if is_dir or ent.get("unpacked") or "link" in ent:
            continue
        with open(os.path.join(src, *p.split("/")), "rb") as f:
            data = f.read()
        ent["size"] = len(data)
        ent["offset"] = str(offset)
        ent["integrity"] = integrity(data)
        chunks.append(data)
        offset += len(data)
    js = json.dumps(hdr, separators=(",", ":")).encode()
    pad = (4 - len(js) % 4) % 4
    header_pickle = struct.pack("<II", 4 + len(js) + pad, len(js)) + js + b"\0" * pad
    size_pickle = struct.pack("<II", 4, len(header_pickle))
    with open(out, "wb") as o:
        o.write(size_pickle)
        o.write(header_pickle)
        for c in chunks:
            o.write(c)
    print("packed", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "extract":
        extract(sys.argv[2], sys.argv[3])
    elif cmd == "pack":
        pack(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
