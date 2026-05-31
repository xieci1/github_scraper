from datetime import datetime

from .ai_search import ai_repository_search_query
from .exporter import repositories_to_excel
from .models import Repository
from .scraper import GitHubScraper
from .summarizer import summarize_repository


def scrape_repositories(
    mode: str,
    language: str = "",
    since: str = "daily",
    username: str = "",
    query: str = "",
) -> tuple[list[Repository], str, str]:
    scraper = GitHubScraper()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")

    if mode == "trending":
        repos = scraper.scrape_trending(language=language, since=since)
        title = f"Trending({since})" + (f" - {language}" if language else "")
        filename = f"github_trending_{timestamp}.xlsx"
    elif mode == "user":
        repos = scraper.scrape_user_repos(username=username)
        title = f"{username} 的仓库"
        filename = f"github_{username}_{timestamp}.xlsx"
    elif mode == "popular":
        repos = scraper.scrape_popular(language=language)
        title = "最热门仓库" + (f" - {language}" if language else "")
        filename = f"github_popular_{timestamp}.xlsx"
    elif mode == "ai_search":
        search_query = ai_repository_search_query(query, language=language) or query.strip()
        if not search_query:
            raise ValueError("请输入搜索需求")
        repos = scraper.scrape_search(search_query=search_query, language=language)
        title = f"AI 搜索结果" + (f" - {language}" if language else "")
        filename = f"github_ai_search_{timestamp}.xlsx"
    else:
        raise ValueError("不支持的抓取模式")

    if not repos:
        raise ValueError("未获取到仓库数据")

    for repo in repos:
        repo.summary = summarize_repository(repo)

    return repos, title, filename


def build_export(
    mode: str,
    language: str = "",
    since: str = "daily",
    username: str = "",
    query: str = "",
) -> tuple[bytes, str]:
    repos, title, filename = scrape_repositories(
        mode=mode,
        language=language,
        since=since,
        username=username,
        query=query,
    )
    return repositories_to_excel(repos, title), filename
