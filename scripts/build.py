#!/usr/bin/env python3
"""docs/ 의 마크다운을 읽어 노션 스타일 뷰어(index.html)가 쓰는 notes.js 를 만든다.

사용법: python3 scripts/build.py
docs/README.md 의 '### <이모지> <분류>' 제목과 그 아래 링크 순서를 사이드바 순서로 쓴다.
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = ROOT / "notes.js"

EMOJI = re.compile(r"^((?:[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿]️?(?:‍[\U0001F000-\U0001FAFF☀-➿]️?)*))\s*")


def nfc(s):
    # macOS 파일 이름은 한글이 자모로 풀린(NFD) 형태라 링크·주소와 맞추려고 NFC 로 바꾼다
    return unicodedata.normalize("NFC", s)


def split_icon(title):
    m = EMOJI.match(title)
    if m:
        return m.group(1), title[m.end():].strip()
    return "", title.strip()


def parse(path):
    text = nfc(path.read_text(encoding="utf-8"))
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"')
            text = text[end + 4:]
    body = text.lstrip("\n")
    # 첫 '# 제목' 은 페이지 제목으로 따로 보여 주므로 본문에서 뺀다
    first = re.match(r"#\s+(.+)\n", body)
    title = meta.get("title")
    if first:
        title = title or first.group(1).strip()
        body = body[first.end():]
    title = title or path.stem.replace("-", " ")
    icon, name = split_icon(title)
    return {
        "icon": icon,
        "title": name,
        "notion_url": meta.get("notion_url", ""),
        "last_edited": meta.get("last_edited", ""),
        "body": body.strip("\n") + "\n",
    }


def main():
    readme = parse(DOCS / "README.md")
    readme["id"] = ""
    readme["path"] = "docs/README.md"

    # README 에서 분류 순서와 페이지 순서를 읽는다
    categories, current = [], None
    for line in nfc((DOCS / "README.md").read_text(encoding="utf-8")).splitlines():
        h = re.match(r"###\s+(.+)", line)
        if h:
            icon, name = split_icon(h.group(1))
            current = {"id": name, "icon": icon, "title": name, "children": []}
            categories.append(current)
            continue
        link = re.search(r"\]\(\./([^)]+)\.md\)", line)
        if link and current is not None:
            current["children"].append(link.group(1))

    known = {c["id"]: c for c in categories}
    pages = {}
    for md in sorted(DOCS.glob("*/*.md")):
        pid = nfc(md.relative_to(DOCS).with_suffix("").as_posix())
        page = parse(md)
        page["id"] = pid
        page["path"] = nfc(md.relative_to(ROOT).as_posix())
        page["parent"] = nfc(md.parent.name)
        pages[pid] = page
        cat = known.get(page["parent"])
        if cat is None:
            cat = {"id": page["parent"], "icon": "", "title": page["parent"], "children": []}
            categories.append(cat)
            known[cat["id"]] = cat
        if pid not in cat["children"]:
            cat["children"].append(pid)

    for cat in categories:
        cat["children"] = [c for c in cat["children"] if c in pages]

    data = {"root": readme, "categories": categories, "pages": pages}
    OUT.write_text(
        "// scripts/build.py 가 만든 파일입니다. 직접 고치지 마세요.\nwindow.NOTES = "
        + json.dumps(data, ensure_ascii=False, indent=1)
        + ";\n",
        encoding="utf-8",
    )
    print(f"notes.js: 분류 {len(categories)}개, 페이지 {len(pages)}개")


if __name__ == "__main__":
    main()
