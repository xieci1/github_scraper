import os
import re
import time
from urllib.parse import quote, urlencode

from scrapling.fetchers import Fetcher

from .models import Repository


GITHUB_BASE = "https://github.com"
GITHUB_API_BASE = "https://api.github.com"
VALID_SINCE = {"daily", "weekly", "monthly"}
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_REQUEST_ATTEMPTS = 3


class GitHubScrapeError(RuntimeError):
    pass


class GitHubScraper:
    def __init__(self) -> None:
        self.fetcher = Fetcher()

    def fetch(self, url: str):
        response = self._request_with_retry(
            url,
            stealthy_headers=True,
            follow_redirects=True,
        )
        if not response or response.status != 200:
            raise GitHubScrapeError(self._format_http_error("请求 GitHub 失败", response))
        return response

    def fetch_optional(self, url: str):
        try:
            return self.fetch(url)
        except GitHubScrapeError:
            return None

    def fetch_json(self, url: str) -> dict:
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-scraper-web"}
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = self._request_with_retry(
            url,
            headers=headers,
            follow_redirects=True,
        )
        if not response or response.status != 200:
            raise GitHubScrapeError(self._format_http_error("请求 GitHub API 失败", response))
        return response.json()

    def scrape_trending(self, language: str = "", since: str = "daily") -> list[Repository]:
        if since not in VALID_SINCE:
            raise ValueError("since must be one of: daily, weekly, monthly")

        lang_path = f"/{quote(language.strip())}" if language.strip() else ""
        page = self.fetch(f"{GITHUB_BASE}/trending{lang_path}?since={since}")

        repos: list[Repository] = []
        for item in page.css("article.Box-row"):
            full_name = attr(item.css("h2 a"), "href").strip("/")
            if not full_name:
                continue
            today_raw = text(item.css("span.d-inline-block.float-sm-right"))
            repos.append(
                Repository(
                    full_name=full_name,
                    description=text(item.css("p")),
                    language=text(item.css('[itemprop="programmingLanguage"]')),
                    stars=parse_number(text(item.css("a[href$='/stargazers']"))),
                    forks=parse_number(text(item.css("a[href$='/forks']"))),
                    today_stars=parse_number(today_raw),
                    url=f"{GITHUB_BASE}/{full_name}",
                )
            )
        return self._hydrate_readmes(repos)

    def scrape_user_repos(self, username: str) -> list[Repository]:
        username = username.strip().strip("/")
        if not username:
            raise ValueError("username is required")

        repos: list[Repository] = []
        page_num = 1
        while True:
            page = self.fetch(f"{GITHUB_BASE}/{quote(username)}?page={page_num}&tab=repositories")
            items = page.css("li[itemprop='owns']")
            if not items:
                break
            for item in items:
                name = text(item.css("a[itemprop='name codeRepository']"))
                if not name:
                    continue
                repos.append(
                    Repository(
                        full_name=f"{username}/{name}",
                        description=text(item.css("p[itemprop='description']")),
                        language=text(item.css("span[itemprop='programmingLanguage']")),
                        stars=parse_number(text(item.css("a[href$='/stargazers']"))),
                        forks=parse_number(text(item.css("a[href$='/forks']"))),
                        updated=attr(item.css("relative-time"), "datetime")[:10],
                        url=f"{GITHUB_BASE}/{username}/{name}",
                    )
                )
            if not first(page.css("a.next_page")):
                break
            page_num += 1
        return self._hydrate_readmes(repos)

    def scrape_popular(self, language: str = "") -> list[Repository]:
        url = f"{GITHUB_API_BASE}/search/repositories?{build_popular_query(language)}"
        payload = self.fetch_json(url)
        return self._repositories_from_search_payload(payload)

    def scrape_search(self, search_query: str, language: str = "") -> list[Repository]:
        url = f"{GITHUB_API_BASE}/search/repositories?{build_search_query(search_query, language)}"
        payload = self.fetch_json(url)
        return self._repositories_from_search_payload(payload)

    def fetch_readme_text(self, repo_url: str) -> str:
        page = self.fetch_optional(repo_url)
        if not page:
            return ""
        return text(page.css("article.markdown-body"))[:6000]

    def _hydrate_readmes(self, repos: list[Repository]) -> list[Repository]:
        for repo in repos:
            repo.readme_text = self.fetch_readme_text(repo.url)
        return repos

    def _request_with_retry(self, url: str, **kwargs):
        last_error: Exception | None = None
        for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
            try:
                response = self.fetcher.get(url, **kwargs)
                if response and response.status in RETRYABLE_STATUS_CODES and attempt < MAX_REQUEST_ATTEMPTS:
                    time.sleep(0.6 * attempt)
                    continue
                return response
            except Exception as exc:
                last_error = exc
                if attempt >= MAX_REQUEST_ATTEMPTS or not self._is_retryable_error(exc):
                    break
                time.sleep(0.6 * attempt)
        if last_error is not None:
            raise last_error
        return None

    def _is_retryable_error(self, exc: Exception) -> bool:
        message = str(exc).lower()
        hints = (
            "curl: (28)",
            "connection was reset",
            "timed out",
            "timeout",
            "temporarily unavailable",
            "connection refused",
            "connection aborted",
        )
        return any(hint in message for hint in hints)

    def _format_http_error(self, prefix: str, response) -> str:
        status = getattr(response, "status", "unknown")
        if status in RETRYABLE_STATUS_CODES:
            return f"{prefix}，状态码：{status}。GitHub 可能临时限流或网络抖动，请稍后重试。"
        return f"{prefix}，状态码：{status}"

    def _repositories_from_search_payload(self, payload: dict) -> list[Repository]:
        repos: list[Repository] = []
        for item in payload.get("items", []):
            full_name = item.get("full_name", "")
            if not full_name:
                continue
            repos.append(
                Repository(
                    full_name=full_name,
                    description=item.get("description") or "",
                    language=item.get("language") or "",
                    stars=int(item.get("stargazers_count") or 0),
                    forks=int(item.get("forks_count") or 0),
                    updated=(item.get("updated_at") or "")[:10],
                    url=item.get("html_url") or f"{GITHUB_BASE}/{full_name}",
                )
            )
        return self._hydrate_readmes(repos)


def first(selectors):
    return selectors[0] if selectors else None


def text(selectors) -> str:
    element = first(selectors)
    return element.get_all_text(strip=True) if element else ""


def attr(selectors, name: str) -> str:
    element = first(selectors)
    return element.attrib.get(name, "") if element else ""


def parse_number(value: str) -> int:
    value = (value or "").strip().lower().replace(",", "")
    match = re.search(r"([\d.]+)\s*([km]?)", value)
    if not match:
        return 0
    number = float(match.group(1))
    suffix = match.group(2)
    if suffix == "k":
        number *= 1000
    elif suffix == "m":
        number *= 1000000
    return int(number)


def normalize_repo_name(href: str) -> str:
    parts = href.strip("/").split("/")
    if len(parts) < 2:
        return ""
    owner, repo = parts[0], parts[1]
    if not owner or not repo or owner in {"topics", "search"}:
        return ""
    return f"{owner}/{repo}"


def build_popular_query(language: str = "") -> str:
    query = "stars:>1"
    if language.strip():
        query += f" language:{language.strip()}"
    return urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": "10"})


def build_search_query(search_query: str, language: str = "") -> str:
    query = re.sub(r"\s+", " ", search_query or "").strip()
    if not query:
        raise ValueError("search query is required")

    lower_query = query.lower()
    if language.strip() and "language:" not in lower_query:
        query += f" language:{language.strip()}"
    if "stars:" not in lower_query:
        query += " stars:>1"
    return urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": "10"})
