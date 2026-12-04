import json
import os
import sys
from datetime import datetime

# scriptsディレクトリを確実にパスに追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scripts.agent_planner import run_planner_agent
from scripts.agent_designer import run_designer_agent
from scripts.agent_qa import run_qa_agent


def resolve_project_slug():
    """
    プロジェクトのスラッグを決める。優先順位:
    1. コマンドライン引数: python main.py 03_cozy_cats
    2. 環境変数 PROJECT_SLUG（GitHub Actions の入力から渡される）
    3. どちらもなければ日付ベースで自動採番: project_YYYYMMDD
       （同名フォルダが既にあれば _2, _3 ... を付ける）
    """
    if len(sys.argv) > 1 and sys.argv[1].strip():
        slug = sys.argv[1].strip()
    elif os.environ.get("PROJECT_SLUG", "").strip():
        slug = os.environ["PROJECT_SLUG"].strip()
    else:
        base = datetime.now().strftime("project_%Y%m%d")
        slug = base
        n = 2
        while os.path.exists(os.path.join("projects", slug)):
            slug = f"{base}_{n}"
            n += 1
    if "/" in slug or "\\" in slug:
        raise ValueError(f"スラッグにパス区切り文字は使えません: {slug}")
    return slug


def resolve_project_theme():
    """
    作りたい物のテーマ・要望（日本語OK）を受け取る。優先順位:
    1. コマンドライン第2引数: python main.py 03_scissors "ハサミ練習帳。対象3〜5歳"
    2. 環境変数 PROJECT_THEME（GitHub Actions の入力から渡される）
    3. どちらもなければ空（テーマなし。企画部が戦略教科書から提案する）
    """
    if len(sys.argv) > 2 and sys.argv[2].strip():
        return sys.argv[2].strip()
    return os.environ.get("PROJECT_THEME", "").strip()


def update_active_project(project_slug, project_theme=""):
    """active_project.json を現在のプロジェクトに更新する。"""
    data = {
        "project_root": f"projects/{project_slug}",
        "project_slug": project_slug,
        "project_theme": project_theme,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open("active_project.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    project_slug = resolve_project_slug()
    project_theme = resolve_project_theme()
    print(f"🚀 KDP企画・設計パイプライン起動 [プロジェクト: {project_slug}]")
    if project_theme:
        print(f"🎯 テーマ・要望: {project_theme}")

    try:
        # 1. 企画部: テーマ・要望＋戦略教科書＋過去の教訓から企画書を作成
        run_planner_agent(project_slug, project_theme)

        # 2. 設計部: 詳細設計書＋画像生成プロンプト集を作成
        run_designer_agent(project_slug)

        # 3. QA・振り返り: 整合性チェック＋教訓ログへの追記
        qa_passed = run_qa_agent(project_slug)

        update_active_project(project_slug, project_theme)

    except Exception as e:
        print(f"\n❌ 【パイプライン緊急停止】エラーが発生しました: {e}")
        sys.exit(1)

    if not qa_passed:
        print("\n⚠️ QAで不合格項目がありました。projects/"
              f"{project_slug}/04_qa_report.md を確認してください。")
        sys.exit(1)

    print(f"\n✨ 設計パッケージが完成しました: projects/{project_slug}/ "
          "（01_plan.md / 02_design.md / 03_prompts.md / 04_qa_report.md）")


if __name__ == "__main__":
    main()
