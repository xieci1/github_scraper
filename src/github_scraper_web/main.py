import sys
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from github_scraper_web.exporter import repositories_to_excel
from github_scraper_web.models import Repository
from github_scraper_web.service import scrape_repositories


load_dotenv()

app = FastAPI(title="GitHub 仓库爬取工具")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

LAST_RESULT: dict[str, object] = {}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "error": "",
            "values": {"mode": "trending", "since": "daily", "language": "", "username": "", "query": ""},
            "rows": [],
            "title": "",
            "filename": "",
        },
    )


@app.post("/scrape")
def scrape(
    request: Request,
    mode: str = Form("trending"),
    language: str = Form(""),
    since: str = Form("daily"),
    username: str = Form(""),
    query: str = Form(""),
):
    values = {"mode": mode, "since": since, "language": language, "username": username, "query": query}
    try:
        repos, title, filename = scrape_repositories(
            mode=mode,
            language=language.strip(),
            since=since,
            username=username.strip(),
            query=query.strip(),
        )
    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {"error": str(exc), "values": values, "rows": [], "title": "", "filename": ""},
            status_code=400,
        )

    LAST_RESULT.clear()
    LAST_RESULT.update({"repos": repos, "title": title, "filename": filename})
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "error": "",
            "values": values,
            "rows": [repo.to_row() for repo in repos],
            "title": title,
            "filename": filename,
        },
    )


@app.get("/download")
def download():
    repos = LAST_RESULT.get("repos")
    title = str(LAST_RESULT.get("title") or "GitHub 仓库数据")
    filename = str(LAST_RESULT.get("filename") or "github_repositories.xlsx")
    if not repos:
        return RedirectResponse(url="/", status_code=303)

    content = repositories_to_excel(repos=list(repos), title=title)  # type: ignore[arg-type]
    encoded_filename = quote(filename)
    headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"}
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("github_scraper_web.main:app", host="127.0.0.1", port=8000, reload=True)
