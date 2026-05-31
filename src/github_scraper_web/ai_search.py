import os
import re

from .summarizer import DEFAULT_MODEL, clean_text


MAX_SEARCH_QUERY_CHARS = 180


def ai_repository_search_query(prompt: str, language: str = "") -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    prompt = clean_text(prompt)
    if not api_key or not prompt:
        return ""

    try:
        from openai import OpenAI

        base_url = os.getenv("OPENAI_BASE_URL") or None
        client = OpenAI(api_key=api_key, base_url=base_url)
        model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "你会把用户的自然语言需求转换成 GitHub repository search 查询语句。"
                        "只输出查询语句本身，不要解释，不要 Markdown。"
                        "可以使用 language、topic、stars、pushed、created 等 GitHub 搜索限定符。"
                    ),
                },
                {
                    "role": "user",
                    "content": "\n".join(
                        [
                            f"需求: {prompt}",
                            f"语言偏好: {clean_text(language) or '无'}",
                            "目标: 找到最相关、Star 较高的公开仓库。",
                        ]
                    ),
                },
            ],
        )
    except Exception:
        return ""

    return sanitize_search_query(getattr(response, "output_text", ""))


def sanitize_search_query(value: str) -> str:
    value = clean_text(value)
    value = re.sub(r"^```(?:[a-zA-Z]+)?|```$", "", value).strip()
    value = value.strip("\"'` ")
    if not value:
        return ""
    return value[:MAX_SEARCH_QUERY_CHARS].strip()
