# 📚 MyNotion

> `mizzking75@gmail.com` 계정의 Notion 워크스페이스(Hyunho)를 GitHub으로 옮긴 아카이브

## 🗂 구성

| 경로 | 내용 |
|---|---|
| [`index.html`](index.html) | 노션처럼 보이는 뷰어: 사이드바 트리 · ⌘K 검색 · 다크 모드 (GitHub Pages 진입점) |
| `notes.js` | 뷰어가 읽는 페이지 목록. `python3 scripts/build.py` 로 다시 만든다 |
| `scripts/build.py` | `archive/` 와 `docs/` 를 읽어 `notes.js` 를 만드는 스크립트 |
| `archive/` | 노션 HTML 내보내기 원본 (2026-12-10, 비공개 페이지 포함 5,358페이지) |
| `archive/attachments/` | 페이지에 들어간 이미지·첨부파일 |
| `docs/` | 2026-03에 일부 페이지를 Markdown으로 옮긴 학습 노트 |
| [`EXCLUDED.md`](EXCLUDED.md) | 용량 때문에 제외한 대용량 첨부파일 목록 |

## ⚠️ 제외한 항목

- **대용량 첨부파일:** 5MB를 넘는 파일과 Keynote/PowerPoint 파일 90개(약 1.8GB)
- **민감정보 페이지:** 계정 비밀번호, 여권번호, 타인 계좌번호가 들어 있는 11개 페이지와 그 첨부파일

## 🌐 보기

`index.html` 을 브라우저로 열면 노션과 같은 화면(사이드바 트리 · 페이지 아이콘 · 즐겨찾기 · ⌘K 검색 · 다크 모드)으로 아카이브 전체를 볼 수 있습니다.
GitHub Pages(Settings → Pages → `main` / root)를 켜면 웹 주소로도 볼 수 있습니다.

```bash
python3 scripts/build.py   # archive/ 나 docs/ 가 바뀌면 notes.js 다시 만들기
```

---

*최초 이관일: 2026-03-05 · 전체 아카이브: 2026-12-10*
