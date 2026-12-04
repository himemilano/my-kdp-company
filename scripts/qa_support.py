import os
import re
from datetime import date

LESSONS_PATH = "knowledge/lessons_learned.md"


def _read_text(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def parse_design_rows(design_text):
    """02_design.md の設計表を解析し (全ページ番号, 線画ページ番号) を返す。"""
    all_pages, illustration_pages = [], []
    for line in design_text.splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|", line)
        if not m:
            continue
        cells = [c.strip() for c in line.split("|")]
        page_type = cells[2] if len(cells) > 2 else ""
        all_pages.append(int(m.group(1)))
        if ("線画" in page_type) or ("イラスト" in page_type):
            illustration_pages.append(int(m.group(1)))
    return all_pages, illustration_pages


def append_lessons(project_slug, status, detail_lines, next_actions):
    """
    knowledge/lessons_learned.md の末尾に、このプロジェクトの記録を追記する。
    既存内容は上書きしない。再実行時はスラッグのマーカーで重複追記を防ぐ。
    戻り値: 追記したら True、既存でスキップしたら False。
    """
    marker = f"<!-- qa-lessons:{project_slug} -->"
    existing = _read_text(LESSONS_PATH)
    if marker in existing:
        print("   - 教訓ログ: このプロジェクトの記録は追記済みのためスキップします")
        return False

    lines = [
        "",
        "",
        f"## 📘 Project Log: {project_slug}（{date.today().isoformat()}）",
        marker,
        f"- **Status**: {status}",
    ]
    for d in detail_lines:
        lines.append(f"- {d}")
    lines.append("- **Next Actions for Agents**:")
    for a in next_actions:
        lines.append(f"  - {a}")
    entry = "\n".join(lines) + "\n"

    with open(LESSONS_PATH, "a", encoding="utf-8") as f:
        f.write(entry)
    print("   - 教訓ログ: knowledge/lessons_learned.md に追記しました")
    return True
