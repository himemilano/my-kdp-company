import os
import re
from datetime import date

from scripts.agent_designer import load_page_count

LESSONS_PATH = "knowledge/lessons_learned.md"


def _read_text(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def _parse_design_rows(design_text):
    """
    02_design.md のページ別設計表を解析する。
    戻り値: (全ページ番号リスト, 線画ページ番号リスト)
    行形式: | <番号> | <種別> | ... |
    """
    all_pages = []
    illustration_pages = []
    for line in design_text.splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|", line)
        if not m:
            continue
        page_no = int(m.group(1))
        cells = [c.strip() for c in line.split("|")]
        # cells[0] は行頭の "|" の前（空）、cells[1]=ページ, cells[2]=種別
        page_type = cells[2] if len(cells) > 2 else ""
        all_pages.append(page_no)
        if ("線画" in page_type) or ("イラスト" in page_type):
            illustration_pages.append(page_no)
    return all_pages, illustration_pages


def _append_lessons(project_slug, status, detail_lines, next_actions):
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


def run_qa_agent(project_slug):
    """
    設計パッケージ（01_plan.md / 02_design.md / 03_prompts.md）の整合性を
    ローカルチェックのみで検証し、04_qa_report.md を作成する。
    Gemini は使わない（API呼び出し 0 回）。
    あわせて lessons_learned.md へ今回の学びを追記する（教訓ループ）。
    戻り値: ハードチェックをすべて通過したら True。
    """
    print("🔍 [QA Gatekeeper] 設計パッケージの整合性検証を実行中...")

    project_root = f"projects/{project_slug}"
    plan_text = _read_text(os.path.join(project_root, "01_plan.md"))
    design_text = _read_text(os.path.join(project_root, "02_design.md"))
    prompts_text = _read_text(os.path.join(project_root, "03_prompts.md"))
    expected_pages = load_page_count()

    checks = []  # (項目, 合格 bool, 詳細)
    warnings = []  # ソフトチェック（不合格にはしない）

    # 1. 成果物の存在
    checks.append(("01_plan.md が存在し空でない", bool(plan_text.strip()), f"{len(plan_text)} 文字"))
    checks.append(("02_design.md が存在し空でない", bool(design_text.strip()), f"{len(design_text)} 文字"))
    checks.append(("03_prompts.md が存在し空でない", bool(prompts_text.strip()), f"{len(prompts_text)} 文字"))

    # 2. 企画書の必須要素
    plan_keywords = {
        "タイトル": ("タイトル" in plan_text) or ("Title" in plan_text),
        "対象読者/ターゲット": ("対象読者" in plan_text) or ("ターゲット" in plan_text),
        "コンセプト": "コンセプト" in plan_text,
        "ページ構成": "ページ構成" in plan_text,
