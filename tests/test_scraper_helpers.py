import pytest

from github_scraper_web.scraper import GitHubScraper, build_popular_query, build_search_query, parse_number


def test_parse_number_supports_suffixes():
    assert parse_number("1,234") == 1234
    assert parse_number("2.5k") == 2500
    assert parse_number("1.2m") == 1200000


def test_popular_query_includes_language():
    query = build_popular_query("Python")

    assert "stars%3A%3E1" in query
    assert "language%3APython" in query
    assert "sort=stars" in query
    assert "order=desc" in query


def test_search_query_adds_language_and_stars():
    query = build_search_query("machine learning", "Python")

    assert "machine+learning" in query
    assert "language%3APython" in query
    assert "stars%3A%3E1" in query


def test_trending_since_validation():
    scraper = GitHubScraper()

    with pytest.raises(ValueError):
        scraper.scrape_trending(since="yearly")


def test_scrape_popular_uses_github_api_counts(monkeypatch):
    scraper = GitHubScraper()
    monkeypatch.setattr(scraper, "fetch_readme_text", lambda url: "")

    def fake_fetch_json(url):
        return {
            "items": [
                {
                    "full_name": "owner/project",
                    "description": "demo",
                    "language": "Python",
                    "stargazers_count": 12345,
                    "forks_count": 678,
                    "updated_at": "2026-05-30T12:00:00Z",
                    "html_url": "https://github.com/owner/project",
                }
            ]
        }

    monkeypatch.setattr(scraper, "fetch_json", fake_fetch_json)

    repos = scraper.scrape_popular("Python")

    assert repos[0].stars == 12345
    assert repos[0].forks == 678
    assert repos[0].updated == "2026-05-30"


def test_scrape_search_uses_github_api_counts(monkeypatch):
    scraper = GitHubScraper()
    monkeypatch.setattr(scraper, "fetch_readme_text", lambda url: "")

    def fake_fetch_json(url):
        return {
            "items": [
                {
                    "full_name": "owner/project",
                    "description": "demo",
                    "language": "Python",
                    "stargazers_count": 12345,
                    "forks_count": 678,
                    "updated_at": "2026-05-30T12:00:00Z",
                    "html_url": "https://github.com/owner/project",
                }
            ]
        }

    monkeypatch.setattr(scraper, "fetch_json", fake_fetch_json)

    repos = scraper.scrape_search("machine learning", "Python")

    assert repos[0].stars == 12345
    assert repos[0].forks == 678
    assert repos[0].updated == "2026-05-30"


def test_fetch_retries_retryable_network_errors(monkeypatch):
    scraper = GitHubScraper()
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        if len(calls) < 3:
            raise RuntimeError("Failed to perform, curl: (28) Recv failure: Connection was reset.")

        class Response:
            status = 200

        return Response()

    monkeypatch.setattr(scraper.fetcher, "get", fake_get)

    response = scraper.fetch("https://github.com")

    assert response.status == 200
    assert len(calls) == 3
