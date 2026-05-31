import os
import re

from .models import Repository


DEFAULT_MODEL = "gpt-5.2"
MAX_CONTEXT_CHARS = 4000


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def rule_summary(repo: Repository) -> str:
    description = clean_text(repo.description)
    readme = clean_text(repo.readme_text)
    language = clean_text(repo.language)

    if description:
        base = description
    elif readme:
        base = readme[:120]
    else:
        base = "该仓库暂未提供足够的公开说明"

    if language and "暂未提供" not in base:
        summary = f"一个以 {language} 为主的项目，主要用于{base}"
    else:
        summary = base

    summary = summary.strip("。.;； ")
    if len(summary) > 80:
        summary = summary[:77].rstrip() + "..."
    return summary + "。"


def ai_summary(repo: Repository) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return ""

    try:
        from openai import OpenAI

        base_url = os.getenv("OPENAI_BASE_URL") or None
        client = OpenAI(api_key=api_key, base_url=base_url)
        model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
        context = "\n".join(
            [
                f"仓库: {repo.full_name}",
                f"语言: {repo.language or '未知'}",
                f"GitHub 描述: {repo.description or '无'}",
                f"README 摘要材料: {clean_text(repo.readme_text)[:MAX_CONTEXT_CHARS] or '无'}",
            ]
        )
        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "你是技术项目分析助手。请用中文输出一句话，说明 GitHub 仓库主要做什么。"
                        "不要营销话术，不要 Markdown，不超过 80 个中文字符。"
                    ),
                },
                {"role": "user", "content": context},
            ],
        )
        text = clean_text(getattr(response, "output_text", ""))
        if text:
            return text[:80].rstrip("。.;； ") + "。"
    except Exception:
        return ""
    return ""


def summarize_repository(repo: Repository) -> str:
    return ai_summary(repo) or rule_summary(repo)
