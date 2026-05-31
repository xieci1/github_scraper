# 常用部署方式

## 静态网站

- 推荐：Netlify、Vercel、Cloudflare Pages
- 常见构建命令：`npm run build`
- 常见产物目录：`dist` 或 `build`

## Node.js 服务

- 推荐：Docker、Railway、Render、VPS
- 常见启动命令：`npm run start`
- 需要配置 `.env`

## Python 服务

- 推荐：Docker、VPS
- 常见启动命令：`python app.py` 或 `uvicorn app:app --host 0.0.0.0 --port 8000`
- 需要配置 `.env`

## Docker Compose 模板

```yaml
services:
  app:
    build: .
    ports:
      - "3000:3000"
    env_file:
      - .env
    restart: unless-stopped
```

