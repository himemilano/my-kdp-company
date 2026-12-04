import os

# 使用モデル（config.yml の api_settings と一致させること）
PRIMARY_MODEL = "gemini-3.8-flash"
FALLBACK_MODEL = "gemini-3.6-flash"


def get_gemini_client():
    """環境変数 GEMINI_API_KEY_MY_KDP から Gemini クライアントを生成する。"""
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY_MY_KDP")
    if not api_key:
        raise ValueError("環境変数 'GEMINI_API_KEY_MY_KDP' が設定されていません。")
    return genai.Client(api_key=api_key)


def generate_text(prompt, agent_name="Agent"):
    """
    主モデル gemini-3.8-flash で生成し、失敗した場合は予備の gemini-3.6-flash に
    切り替えて再試行する共通ヘルパー。両モデルとも失敗した場合は最後の例外を投げる。
    戻り値は生成されたテキスト（文字列）。
    """
    client = get_gemini_client()
    response = None
    last_error = None
    for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            break
        except Exception as e:
            print(f"⚠️ [{agent_name}] {model_name} で生成に失敗: {e}")
            last_error = e
    if response is None:
        raise last_error
    return response.text
