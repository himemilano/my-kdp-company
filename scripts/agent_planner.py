import os

from scripts.gemini_client import generate_text


def _read_text(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def _load_page_count(default=50):
    """config.yml の book_specs.page_count を読む（失敗時は default）。"""
    try:
        import yaml

        with open("config.yml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return int(config.get("book_specs", {}).get("page_count", default))
    except Exception:
        return default


def run_planner_agent(project_slug, project_theme=""):
    print(f"📋 [Planner Agent] プロジェクト '{project_slug}' の企画立案を開始中...")
    if project_theme and project_theme.strip():
        print(f"🎯 テーマ・要望: {project_theme.strip()}")

    knowledge_text = _read_text("knowledge/4_genre_strategy.md")
    lessons_text = _read_text("knowledge/lessons_learned.md")
    page_count = _load_page_count()

    theme_block = ""
    if project_theme and project_theme.strip():
        theme_block = f"""
    【今回のテーマ・要望（最優先で反映すること）】
    {project_theme.strip()}

    ※ プロジェクト名 '{project_slug}' はフォルダ名にすぎません。企画の内容は、上記のテーマ・要望を中心に組み立ててください。テーマが戦略教科書の想定ジャンルと異なる場合も、テーマを優先し、教科書からは品質基準や市場向けの考え方だけを適用してください。
    """

    prompt = f"""
    あなたはAmazon KDPのトッププロデューサー兼エージェントです。
    以下の組織の戦略教科書と過去の学びを完全に遵守し、新規プロジェクト '{project_slug}' のための企画書（Markdown形式）を生成してください。
    {theme_block}
    【組織の戦略教科書】
    {knowledge_text}

    【過去の学び・教訓】
    {lessons_text}

    出力フォーマット：
    - プロジェクトタイトル（英語）
    - 対象読者・ターゲット層
    - コンセプトの概要（US市場向け）
    - 総ページ数（数字で明記すること。原則として {page_count} ページに合わせる）
    - ページ構成案の概要（前半・中盤・後半でモチーフや難易度をどう変化させるかまで具体的に）
    """

    plan_text = generate_text(prompt, agent_name="Planner Agent")

    project_root = f"projects/{project_slug}"
    os.makedirs(project_root, exist_ok=True)

    plan_path = os.path.join(project_root, "01_plan.md")
    with open(plan_path, "w", encoding="utf-8") as f:
        f.write(plan_text)

    print(f"✅ 企画立案が完了しました: {plan_path}")
    return plan_text
