import os
import re
from datetime import date

from scripts.agent_designer import load_page_count
from scripts.qa_support import append_lessons, parse_design_rows


def _read_text(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

def run_qa_agent(project_slug):
    """
    設計パッケージ（01_plan/02_design/03_prompts）の整合性をローカル検証し、
    04_qa_report.md を作る。Gemini は使わない。教訓ログへの追記も行う。
    戻り値: ハードチェックをすべて通過したら True。
    """
    print("🔍 [QA Gatekeeper] 設計パッケージの整合性検証を実行中...")
    project_root = f"projects/{project_slug}"
    plan_text = _read_text(os.path.join(project_root, "01_plan.md"))
    design_text = _read_text(os.path.join(project_root, "02_design.md"))
    prompts_text = _read_text(os.path.join(project_root, "03_prompts.md"))
    expected_pages = load_page_count()
    checks, warnings = [], []

    for name, text in (("01_plan.md", plan_text), ("02_design.md", design_text), ("03_prompts.md", prompts_text)):
        checks.append((f"{name} が存在し空でない", bool(text.strip()), f"{len(text)} 文字"))

    plan_keywords = {
        "タイトル": ("タイトル" in plan_text) or ("Title" in plan_text),
        "対象読者/ターゲット": ("対象読者" in plan_text) or ("ターゲット" in plan_text),
        "コンセプト": "コンセプト" in plan_text,
        "ページ構成": "ページ構成" in plan_text,
    }
    missing_kw = [k for k, ok in plan_keywords.items() if not ok]
    checks.append(("企画書の必須要素（タイトル/対象読者/コンセプト/ページ構成）", not missing_kw,
                   "すべて含む" if not missing_kw else f"不足: {', '.join(missing_kw)}"))

    all_pages, illustration_pages = parse_design_rows(design_text)
    unique_pages = sorted(set(all_pages))
    expected_list = list(range(1, expected_pages + 1))
    checks.append((f"設計表のページ数（期待 {expected_pages} ページ）", unique_pages == expected_list,
                   f"検出 {len(unique_pages)} ページ" + ("" if unique_pages == expected_list else f" / ページ番号: {unique_pages[:5]}...")))
    dup_pages = sorted({p for p in all_pages if all_pages.count(p) > 1})
    checks.append(("設計表のページ番号に重複がない", not dup_pages,
                   "重複なし" if not dup_pages else f"重複: {dup_pages}"))

    prompt_pages = sorted({int(n) for n in re.findall(r"^###\s*Page\s*(\d+)", prompts_text, re.M)})
    checks.append(("プロンプト件数 = 設計表の線画ページ数", prompt_pages == sorted(set(illustration_pages)),
                   f"プロンプト {len(prompt_pages)} 件 / 線画ページ {len(set(illustration_pages))} 件"))
    has_style_block = ("Style Block" in prompts_text) or ("スタイルブロック" in prompts_text)
    checks.append(("プロンプト集に共通 Style Block がある", has_style_block, "あり" if has_style_block else "なし"))

    m = re.search(r"(\d+)\s*(?:ページ|pages)", plan_text)
    if m and int(m.group(1)) != expected_pages:
        warnings.append(f"企画書に記載の総ページ数（{m.group(1)}）が config の {expected_pages} ページと異なります")

    passed = all(ok for _, ok, _ in checks)
    status = "PASS" if passed and not warnings else ("PASS（警告あり）" if passed else "FAIL")

    report_lines = [
        f"# QAレポート — {project_slug}", "",
        f"- 実行日: {date.today().isoformat()}",
        f"- 総合判定: {'✅' if passed else '❌'} {status}", "",
        "## チェック結果", "",
        "| # | 項目 | 判定 | 詳細 |", "|---|---|---|---|",
    ]
    for i, (name, ok, detail) in enumerate(checks, start=1):
        report_lines.append(f"| {i} | {name} | {'✅ 合格' if ok else '❌ 不合格'} | {detail} |")
    report_lines += ["", "## 警告（ソフトチェック）", ""]
    report_lines += [f"- ⚠️ {w}" for w in warnings] if warnings else ["- なし"]
    report_lines += ["", "## 教訓ログへの追記", "",
                     "- knowledge/lessons_learned.md へ本プロジェクトの記録を追記します（再実行時は重複しません）。", ""]
    report_path = os.path.join(project_root, "04_qa_report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print(f"✅ QAレポートを作成しました: {report_path}")

    failed_items = [name for name, ok, _ in checks if not ok]
    detail_lines = [
        "成果物: 01_plan.md / 02_design.md / 03_prompts.md / 04_qa_report.md",
        f"設計ページ数: {len(unique_pages)} ページ（線画 {len(set(illustration_pages))} ページ）",
        f"QA判定: {status}",
    ]
    if failed_items:
        detail_lines.append(f"不合格項目: {', '.join(failed_items)}")
    if warnings:
        detail_lines.append(f"警告: {'; '.join(warnings)}")
    next_actions = [f"次回は「{name}」を生成段階で満たすこと" for name in failed_items]
    next_actions += [f"警告の解消: {w}" for w in warnings]
    if not next_actions:
        next_actions = ["今回の設計水準（ページ網羅・プロンプト整合・スタイル統一）を次回も維持すること"]
    append_lessons(project_slug, "SUCCESS" if passed else "ISSUES FOUND", detail_lines, next_actions)

    print("🎉 [QA Gatekeeper] 整合性チェックに合格しました。" if passed
          else "❌ [QA Gatekeeper] 不合格項目があります。04_qa_report.md を確認してください。")
    return passed
