from github_scraper_web.models import Repository
from github_scraper_web import summarizer


def test_ai_summary_passes_base_url_to_client(monkeypatch):
    captured = {}

    class FakeResponses:
        def create(self, **kwargs):
            class Response:
                output_text = "这是一个测试简介。"

            captured["create"] = kwargs
            return Response()

    class FakeClient:
        def __init__(self, api_key, base_url=None):
            captured["api_key"] = api_key
            captured["base_url"] = base_url
            self.responses = FakeResponses()

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://proxy.example.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "custom-model")
    monkeypatch.setattr("openai.OpenAI", FakeClient)

    result = summarizer.ai_summary(Repository(full_name="owner/repo", description="demo"))

    assert result == "这是一个测试简介。"
    assert captured["api_key"] == "test-key"
    assert captured["base_url"] == "https://proxy.example.com/v1"
    assert captured["create"]["model"] == "custom-model"
