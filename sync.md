# 代码同步流程

这份文档记录本地修改后推送到 GitHub，以及服务器拉取更新的标准流程。

## 本地修改后推送

在本地开发机上：

```bash
cd /g/code/python/ai-coding-workspace
git status
git add .
git commit -m "your message"
git push
```

如果只是想提交部分文件，可以把 `git add .` 换成指定文件：

```bash
git add README.md src/github_scraper_web/main.py
```

## 服务器拉取更新

在服务器上首次使用时，先克隆仓库：

```bash
cd /root
git clone git@github.com:xieci1/github_scraper.git
cd github_scraper
```

之后每次本地推送完成，服务器上直接拉取更新：

```bash
cd /root/github_scraper
git pull
```

## 常见更新流程

本地改代码后：

```bash
git add .
git commit -m "update feature"
git push
```

服务器同步更新后：

```bash
cd /root/github_scraper
git pull
```

## 服务器启动

拉取完成后，如果依赖或代码有变化，可以重新安装依赖并启动：

```bash
cd /root/github_scraper
source .venv/bin/activate
pip install -r requirements.txt
uvicorn github_scraper_web.main:app --host 0.0.0.0 --port 8000
```

## 注意事项

- `.env` 不要提交到 GitHub。
- 如果服务器和本地都要用环境变量，建议各自维护本机的 `.env` 文件。
- 服务器上 `git pull` 前，确保没有未保存的重要改动。
