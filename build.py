"""Build and install the Korean patch into Antigravity's app.asar.

usage:
  python build.py apply     # back up original (once), patch, install
  python build.py restore   # put the original app.asar back
  python build.py build     # only build out/app.asar (no install)
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asar_tool  # noqa: E402

APP_DIR = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "Antigravity")
ASAR = os.path.join(APP_DIR, "resources", "app.asar")
BACKUP_DIR = os.path.join(HERE, "backup")
OUT = os.path.join(HERE, "out", "app.asar")
MARK = "// ==== Antigravity 한글 패치 (antigravity-ko) ===="


def app_version(asar):
    hdr, base = asar_tool.read_header(asar)
    ent = hdr["files"]["package.json"]
    with open(asar, "rb") as f:
        f.seek(base + int(ent["offset"]))
        return json.loads(f.read(ent["size"]))["version"]


def is_patched(asar):
    return MARK.encode("utf-8") in open(asar, "rb").read()


def load_dict():
    d = {}
    for p in sorted(glob.glob(os.path.join(HERE, "dict", "ko_*.json"))):
        with open(p, encoding="utf-8") as f:
            d.update(json.load(f))
    return d


def source_asar():
    """Unpatched asar matching the installed version (backs it up if new)."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if not is_patched(ASAR):
        ver = app_version(ASAR)
        dst = os.path.join(BACKUP_DIR, f"app.asar.{ver}")
        if not os.path.exists(dst):
            shutil.copy2(ASAR, dst)
            print("backed up original ->", dst)
        return dst
    ver = app_version(ASAR)
    dst = os.path.join(BACKUP_DIR, f"app.asar.{ver}")
    if os.path.exists(dst):
        return dst
    sys.exit(f"installed app.asar is already patched and no backup for version {ver} exists")


def build():
    src = source_asar()
    work = tempfile.mkdtemp(prefix="agy-ko-")
    try:
        asar_tool.extract(src, work)
        preload = os.path.join(work, "dist", "preload.js")
        code = open(preload, encoding="utf-8").read()
        d = load_dict()
        tr = open(os.path.join(HERE, "translator.js"), encoding="utf-8").read()
        tr = tr.replace("/*__KO_DICT__*/{}", json.dumps(d, ensure_ascii=False))
        pats = []
        pp = os.path.join(HERE, "dict", "patterns.json")
        if os.path.exists(pp):
            with open(pp, encoding="utf-8") as f:
                pats = json.load(f)
        tr = tr.replace("/*__KO_PATTERNS__*/[]", json.dumps(pats, ensure_ascii=False))
        with open(preload, "w", encoding="utf-8") as f:
            f.write(code + "\n" + tr)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        asar_tool.pack(work, src, OUT)
        print(f"dictionary entries: {len(d)}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    # syntax check of the patched preload
    chk = tempfile.mkdtemp(prefix="agy-ko-chk-")
    try:
        asar_tool.extract(OUT, chk)
        r = subprocess.run(["node", "--check", os.path.join(chk, "dist", "preload.js")],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("preload syntax check failed:\n" + r.stderr)
        print("preload syntax OK")
    finally:
        shutil.rmtree(chk, ignore_errors=True)


def app_running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Antigravity.exe"], capture_output=True, text=True)
    return "Antigravity.exe" in r.stdout


def install():
    if app_running():
        sys.exit("Antigravity가 실행 중입니다. 앱을 완전히 종료한 뒤 다시 실행하세요.")
    shutil.copyfile(OUT, ASAR)
    print("installed ->", ASAR)


def restore():
    if app_running():
        sys.exit("Antigravity가 실행 중입니다. 앱을 완전히 종료한 뒤 다시 실행하세요.")
    ver = app_version(ASAR)
    src = os.path.join(BACKUP_DIR, f"app.asar.{ver}")
    if not os.path.exists(src):
        sys.exit(f"no backup for version {ver}")
    shutil.copyfile(src, ASAR)
    print("restored original", ver)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "apply"
    if cmd == "build":
        build()
    elif cmd == "apply":
        build()
        install()
    elif cmd == "restore":
        restore()
    else:
        sys.exit(__doc__)
