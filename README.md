# GitHub 仓库爬取 Web 工具

这是一个 Python FastAPI Web 工具，用于爬取 GitHub 仓库信息并导出 Excel。
导出的 `.xlsx` 会包含每个仓库的基础信息、链接，以及一列中文“简要简介”。

## 用法

```bash
pip install -r requirements.txt
uvicorn github_scraper_web.main:app --reload
```

打开：

```text
http://127.0.0.1:8000/
```

## 抓取模式

- Trending：按 `daily`、`weekly`、`monthly` 抓取近期热门仓库，可选语言。
- 最热门仓库：按 Star 总数降序抓取 GitHub 热门仓库，可选语言。
- 用户仓库：输入 GitHub 用户名，抓取该用户公开仓库。

## 简介生成

工具会尝试抓取每个仓库 README，并生成一条中文简介：

- 配置 `OPENAI_API_KEY` 时，优先使用 OpenAI 生成简介。
- 使用中转服务时，额外配置 `OPENAI_BASE_URL`。
- 没有 API Key 或 AI 调用失败时，自动使用规则简介兜底。

可选环境变量：

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-5.2
GITHUB_TOKEN=
```

## 项目目录

```text
.
├── AGENTS.md
├── README.md
├── commands.md
├── deploy.md
├── docs/
│   └── requirements.md
├── src/
│   └── github_scraper_web/
└── tests/
```

更多命令见 `commands.md`。

代码同步流程见 `sync.md`。
