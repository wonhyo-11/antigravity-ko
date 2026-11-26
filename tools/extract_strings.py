"""Antigravity 화면 코드(main.js)에서 번역 후보 문구를 뽑아 아직 단어장에 없는 것만 보여 줍니다.

main.js 받기 (Antigravity 실행 중일 때, 포트는 앱 로그나 개발자 도구에서 확인):
  curl -sk -o main.js https://127.0.0.1:<port>/main.js

usage:
  python tools/extract_strings.py main.js missing.json
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KEYS = (r"(?:children|placeholder|title|label|\"aria-label\"|tooltip|description|text|buttonText|"
        r"confirmText|cancelText|header|subtitle|message|emptyText|heading)")
PATS = [
    re.compile(KEYS + r'\s*:\s*\[?\s*"((?:[^"\\]|\\.){1,400})"'),
    re.compile(KEYS + r"\s*:\s*\[?\s*'((?:[^'\\]|\\.){1,400})'"),
    re.compile(KEYS + r"\s*:\s*\[?\s*`([^`$]{1,400})`"),
]


def human(s):
    t = s.strip()
    if len(t) < 2 or not re.search(r"[A-Za-z]{2}", t):
        return False
    if re.fullmatch(r"[a-z0-9_\-./:]+", t):
        return False
    if re.search(r"[{}<>=;]|^https?:|\\n", t):
        return False
    if re.fullmatch(r"[a-z]+(?:[A-Z][a-z0-9]*)+", t):
        return False
    return True


def main(js_path, out_path):
    js = open(js_path, encoding="utf-8", errors="replace").read()
    found = set()
    for p in PATS:
        for m in p.finditer(js):
            s = m.group(1)
            if "\\" in s:
                try:
                    s = json.loads('"' + s.replace('"', '\\"') + '"')
                except Exception:
                    pass
            if human(s):
                found.add(s)
    have = {}
    for p in glob.glob(os.path.join(HERE, "dict", "ko_*.json")):
        have.update(json.load(open(p, encoding="utf-8")))
    missing = sorted(s for s in found if s not in have)
    json.dump({s: "" for s in missing}, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"candidates={len(found)} already translated={len(found) - len(missing)} missing={len(missing)} -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
