from github_scraper_web.models import Repository
from github_scraper_web.summarizer import rule_summary


def test_rule_summary_uses_description():
    repo = Repository(
        full_name="owner/project",
        description="A framework for building web applications",
        language="Python",
    )

    assert rule_summary(repo) == "一个以 Python 为主的项目，主要用于A framework for building web applications。"


def test_rule_summary_falls_back_to_readme():
    repo = Repository(
        full_name="owner/project",
        readme_text="This project provides reusable command line tools for data exports.",
    )

    assert "This project provides reusable command line tools" in rule_summary(repo)


def test_rule_summary_handles_missing_context():
    repo = Repository(full_name="owner/project")

    assert rule_summary(repo) == "该仓库暂未提供足够的公开说明。"
