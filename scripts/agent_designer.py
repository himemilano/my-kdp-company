import os

from scripts.gemini_client import generate_text


def _read_text(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def load_page_count(default=50):
    """config.yml の book_specs.page_count を読む（失敗時は default）。QAからも使う。"""
    try:
        import yaml

        with open("config.yml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return int(config.get("book_specs", {}).get("page_count", default))
    except Exception:
        return default


def run_designer_agent(project_slug):
    """企画書から詳細設計書とプロンプト集を生成する。Gemini 呼び出しは 2 回。"""
    print(f"🎨 [Designer Agent] プロジェクト '{project_slug}' の詳細設計を開始中...")
    project_root = f"projects/{project_slug}"
    plan_text = _read_text(os.path.join(project_root, "01_plan.md"))
    if not plan_text:
        raise RuntimeError("企画書が見つかりません（Planner を先に実行してください）")
    knowledge_text = _read_text("knowledge/4_genre_strategy.md")
    lessons_text = _read_text("knowledge/lessons_learned.md")
    page_count = load_page_count()

    design_prompt = f"""
    あなたはAmazon KDP向け塗り絵本の専門デザイナーです。
    以下の企画書・戦略教科書・過去の学びに基づき、プロジェクト '{project_slug}' の
    詳細設計書を Markdown 形式で作成してください。画像生成そのものは行いません。
    この設計書を見れば、担当者がそのまま制作に入れるレベルの具体性が必要です。

    【企画書】
    {plan_text}

    【組織の戦略教科書】
    {knowledge_text}

    【過去の学び・教訓】
    {lessons_text}

    出力フォーマット（厳守）：
    1. 「# 詳細設計書 — {project_slug}」のタイトル行
    2. 「## 書誌情報サマリー」: タイトル（英語）、想定ページ数 {page_count} ページ、判型 8.5×11 インチ、片面印刷前提（裏写り防止レイアウト）
    3. 「## スタイルガイド」: 線画の線の太さ・線質、ネガティブスペース（余白）65%以上、安全マージン 0.5 インチ、グレースケール・グラデーション禁止、モチーフの正確性など、制作時の統一ルールを箇条書きで
    4. 「## ページ別設計表」: 以下の列を持つ Markdown 表で、全 {page_count} ページ分を 1 行ずつ漏れなく書くこと
       | ページ | 種別 | モチーフ(EN) | モチーフ(JP) | 構図 | 複雑度 | 備考 |
       - 種別は、奇数ページ＝「線画」、偶数ページ＝「テキスト」（見開きで左がテキスト、右が線画の構成）
       - 行は必ず「| 1 | 線画 | ...」のようにページ番号から始めること（機械チェックのため）
       - モチーフは企画書のページ構成案に沿い、前半は単純・中盤は標準・後半は精細と複雑度に変化をつけること
       - テキストページの行は、モチーフ欄にそのページのタイトル/解説テーマを書くこと
    5. 「## 制作時の注意点」: 裁ち落とし（ブリード）領域への線画のはみ出し禁止、バーコード領域など、印刷工程上の注意
    """
    design_text = generate_text(design_prompt, agent_name="Designer Agent")
    design_path = os.path.join(project_root, "02_design.md")
    with open(design_path, "w", encoding="utf-8") as f:
        f.write(design_text)
    print(f"✅ 詳細設計書を作成しました: {design_path}")

    prompts_prompt = f"""
    あなたは画像生成AIのプロンプトエンジニアです。
    以下の詳細設計書に基づき、プロジェクト '{project_slug}' の画像生成プロンプト集を
    Markdown 形式で作成してください。プロンプト本文はすべて英語で書いてください。

    【詳細設計書】
    {design_text}

    出力フォーマット（厳守）：
    1. 「# 画像生成プロンプト集 — {project_slug}」のタイトル行
    2. 「## Style Block（共通スタイル指定）」: 全ページ共通の英語スタイル文字列を ``` のコードブロックで 1 つだけ示すこと。
       例: black and white coloring book page, clean bold outlines, no shading, no grayscale, no color, generous white space (at least 65% negative space), ultra-fine line art, botanical accuracy, white background
       （モチーフのジャンルに合わせて内容は調整してよいが、「塗り絵・白黒線画・陰影なし・余白多め」の趣旨は必ず含めること）
    3. 「## Page Prompts」: 設計表の「線画」ページについて、1 ページにつき 1 件、以下の形式で書くこと
       ### Page <ページ番号> — <モチーフ(EN)>
       の見出しの直後に、``` のコードブロックでプロンプト全文を示す。
       各プロンプトは Style Block の内容＋そのページ固有のモチーフ・構図・複雑度を含む、
       単体でコピーしてそのまま画像生成に使える完結した文章にすること。
       テキストページ分のプロンプトは不要。
    """
    prompts_text = generate_text(prompts_prompt, agent_name="Designer Agent")
    prompts_path = os.path.join(project_root, "03_prompts.md")
    with open(prompts_path, "w", encoding="utf-8") as f:
        f.write(prompts_text)
    print(f"✅ 画像生成プロンプト集を作成しました: {prompts_path}")
    return {"design": design_text, "prompts": prompts_text}
