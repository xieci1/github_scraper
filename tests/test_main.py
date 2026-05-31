from fastapi.testclient import TestClient

from github_scraper_web import main
from github_scraper_web.models import Repository


def test_scrape_displays_results_and_download(monkeypatch):
    repo = Repository(
        full_name="owner/project",
        description="demo repository",
        summary="这是一个演示项目。",
        language="Python",
        stars=12,
        forks=3,
        url="https://github.com/owner/project",
    )

    def fake_scrape_repositories(mode: str, language: str, since: str, username: str, query: str = ""):
        return [repo], "测试结果", "test.xlsx"

    monkeypatch.setattr(main, "scrape_repositories", fake_scrape_repositories)
    main.LAST_RESULT.clear()

    client = TestClient(main.app)
    response = client.post(
        "/scrape",
        data={"mode": "popular", "language": "Python", "since": "daily", "username": ""},
    )

    assert response.status_code == 200
    assert "owner/project" in response.text
    assert "这是一个演示项目。" in response.text
    assert "下载 Excel" in response.text

    download = client.get("/download")

    assert download.status_code == 200
    assert download.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


def test_ai_search_mode_uses_query(monkeypatch):
    repo = Repository(
        full_name="owner/project",
        description="demo repository",
        summary="这是一个演示项目。",
        language="Python",
        stars=12,
        forks=3,
        url="https://github.com/owner/project",
    )

    def fake_scrape_repositories(mode: str, language: str, since: str, username: str, query: str):
        assert mode == "ai_search"
        assert query == "找一个 Python 的项目"
        return [repo], "AI 搜索结果", "ai.xlsx"

    monkeypatch.setattr(main, "scrape_repositories", fake_scrape_repositories)
    main.LAST_RESULT.clear()

    client = TestClient(main.app)
    response = client.post(
        "/scrape",
        data={
            "mode": "ai_search",
            "language": "Python",
            "since": "daily",
            "username": "",
            "query": "找一个 Python 的项目",
        },
    )

    assert response.status_code == 200
    assert "AI 搜索结果" in response.text
    assert "找一个 Python 的项目" in response.text
