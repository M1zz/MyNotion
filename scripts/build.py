#!/usr/bin/env python3
"""archive/ (노션 HTML 내보내기) 와 docs/ (마크다운 노트) 를 읽어
노션 스타일 뷰어(index.html)가 쓰는 notes.js 를 만든다.

사용법: python3 scripts/build.py

notes.js 구조
  window.NOTES = {
    sections: [{key, label, roots: [id...]}],   사이드바 구역 (팀스페이스, 개인 페이지, 마크다운 노트)
    nodes: {id: {t, ic, k, p, c, e, u, b}}      t 제목, ic 아이콘(이모지 또는 이미지 주소), k 종류,
                                                 p 파일 경로, c 하위 id 목록, e 최종 편집일, u 노션 주소, b 마크다운 본문
  }
  종류(k): "html" 노션 내보내기 페이지, "folder" 페이지 없이 폴더만 있는 항목, "md" 마크다운 페이지, "mdcat" 마크다운 분류
"""
import html
import json
import os
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
DOCS = ROOT / "docs"
OUT = ROOT / "notes.js"

HEX = re.compile(r"\s([0-9a-f]{32})$")
EMOJI = re.compile(r"^((?:[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿]️?(?:‍[\U0001F000-\U0001FAFF☀-➿]️?)*))\s*")
TITLE = re.compile(r'<h1 class="page-title"[^>]*>(.*?)</h1>', re.S)
ICON_EMOJI = re.compile(r'<div class="page-header-icon[^"]*"><span class="icon"(?: data-emoji="([^"]*)")?>(.*?)</span>', re.S)
ICON_IMG = re.compile(r'<div class="page-header-icon[^"]*"><img class="icon[^"]*" src="([^"]+)"')
TAG = re.compile(r"<[^>]+>")
COLLATE = lambda s: s.casefold()


def nfc(s):
    # macOS 디스크의 한글 파일 이름은 자모가 풀린(NFD) 형태라 링크·주소와 맞추려고 NFC 로 바꾼다
    return unicodedata.normalize("NFC", s)


def rel(p):
    return nfc(p.relative_to(ROOT).as_posix())


def split_icon(title):
    m = EMOJI.match(title)
    if m:
        return m.group(1), title[m.end():].strip()
    return "", title.strip()


# ---------------------------------------------------------------- archive/
def read_html_page(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    i = text.find("<header>")
    head = text[i:i + 6000] if i >= 0 else ""
    m = TITLE.search(head)
    title = html.unescape(TAG.sub("", m.group(1))).strip() if m else ""
    icon = ""
    m = ICON_EMOJI.search(head)
    if m:
        icon = html.unescape(m.group(1) or TAG.sub("", m.group(2))).strip()
    else:
        m = ICON_IMG.search(head)
        if m:
            src = html.unescape(m.group(1))
            if not re.match(r"^(https?:|data:)", src):
                # 상대 경로 이미지는 저장소 루트 기준으로 바꾼다
                src = rel((path.parent / src).resolve()) if (path.parent / src).exists() else ""
            icon = src
    return title, icon


def build_archive(nodes):
    """archive/<구역>/ 아래를 훑어 트리를 만든다. 'X <hex>.html' 의 하위 페이지는 같은 폴더의 'X/' 안에 있다."""
    sections = []

    def walk(directory):
        """directory 안의 항목들을 노드로 만들고, 그 id 목록을 돌려준다."""
        entries = sorted(os.listdir(directory))
        files = [e for e in entries if e.endswith(".html")]
        dirs = [e for e in entries if (directory / e).is_dir()]
        ids, page_by_stem = [], {}
        for f in files:
            stem = f[:-5]
            m = HEX.search(stem)
            pid = m.group(1) if m else nfc(rel(directory / f))
            name = stem[: m.start()] if m else stem
            title, icon = read_html_page(directory / f)
            nodes[pid] = {"t": title or nfc(name), "k": "html", "p": rel(directory / f), "c": []}
            if icon:
                nodes[pid]["ic"] = icon
            page_by_stem.setdefault(nfc(name), pid)
            ids.append(pid)
        for d in dirs:
            child_ids = walk(directory / d)
            owner = page_by_stem.get(nfc(d))
            if owner:
                nodes[owner]["c"].extend(child_ids)
            elif re.fullmatch(r"[0-9a-f]{32}|[0-9a-f-]{36}", d):
                # 팀스페이스 id 처럼 이름 없는 폴더는 한 단계 걷어 낸다
                ids.extend(child_ids)
            elif child_ids:
                fid = "f:" + rel(directory / d)
                nodes[fid] = {"t": nfc(d), "k": "folder", "c": child_ids}
                ids.append(fid)
        ids.sort(key=lambda x: COLLATE(nodes[x]["t"]))
        for i in ids:
            nodes[i]["c"].sort(key=lambda x: COLLATE(nodes[x]["t"]))
        return ids

    labels = {"General": "팀스페이스", "Private & Shared": "개인 페이지"}
    order = ["General", "Private & Shared"]
    if not ARCHIVE.exists():
        return sections
    tops = [d for d in order if (ARCHIVE / d).is_dir()] + sorted(
        d for d in os.listdir(ARCHIVE) if (ARCHIVE / d).is_dir() and d not in order and d != "attachments")
    for top in tops:
        roots = walk(ARCHIVE / top)
        if top == "General":
            # 노션 사이드바처럼 팀스페이스 이름 아래에 페이지를 둔다
            tid = "f:archive/General"
            nodes[tid] = {"t": "General", "k": "folder", "ic": "🏢", "c": roots}
            roots = [tid]
        sections.append({"key": top, "label": labels.get(top, nfc(top)), "roots": roots})
    return sections


# ---------------------------------------------------------------- docs/
def read_md(path):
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
    first = re.match(r"#\s+(.+)\n", body)
    title = meta.get("title")
    if first:
        title = title or first.group(1).strip()
        body = body[first.end():]
    icon, name = split_icon(title or path.stem.replace("-", " "))
    node = {"t": name, "k": "md", "p": rel(path), "c": [], "b": body.strip("\n") + "\n"}
    if icon:
        node["ic"] = icon
    if meta.get("notion_url"):
        node["u"] = meta["notion_url"]
    if meta.get("last_edited"):
        node["e"] = meta["last_edited"]
    return node


def build_docs(nodes):
    readme = DOCS / "README.md"
    if not readme.exists():
        return None
    root = read_md(readme)
    nodes["md:"] = root
    cats, current = [], None
    for line in nfc(readme.read_text(encoding="utf-8")).splitlines():
        h = re.match(r"###\s+(.+)", line)
        if h:
            icon, name = split_icon(h.group(1))
            current = "md:cat:" + name
            nodes[current] = {"t": name, "k": "mdcat", "c": []}
            if icon:
                nodes[current]["ic"] = icon
            cats.append(current)
            continue
        link = re.search(r"\]\(\./([^)]+)\.md\)", line)
        if link and current:
            nodes[current]["c"].append("md:" + link.group(1))
    for md in sorted(DOCS.glob("*/*.md")):
        pid = "md:" + nfc(md.relative_to(DOCS).with_suffix("").as_posix())
        nodes[pid] = read_md(md)
        cat = "md:cat:" + nfc(md.parent.name)
        if cat not in nodes:
            nodes[cat] = {"t": nfc(md.parent.name), "k": "mdcat", "c": []}
            cats.append(cat)
        if pid not in nodes[cat]["c"]:
            nodes[cat]["c"].append(pid)
    for c in cats:
        nodes[c]["c"] = [x for x in nodes[c]["c"] if x in nodes]
    root["c"] = cats
    return {"key": "docs", "label": "마크다운 노트", "roots": ["md:"]}


def main():
    nodes = {}
    sections = build_archive(nodes)
    docs = build_docs(nodes)
    if docs:
        sections.append(docs)
    for n in nodes.values():
        if not n["c"]:
            del n["c"]
    data = {"sections": sections, "nodes": nodes}
    OUT.write_text(
        "// scripts/build.py 가 만든 파일입니다. 직접 고치지 마세요.\nwindow.NOTES = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    kinds = {}
    for n in nodes.values():
        kinds[n["k"]] = kinds.get(n["k"], 0) + 1
    print(f"notes.js: {OUT.stat().st_size / 1024:.0f}KB, " + ", ".join(f"{k} {v}" for k, v in kinds.items()))
    for s in sections:
        print(f"  {s['label']}: 최상위 {len(s['roots'])}개")


if __name__ == "__main__":
    main()
