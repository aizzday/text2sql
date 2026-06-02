"""
FastAPI 主入口
===============
启动 Text2SQL 翻译服务的后端。
"""

import uvicorn
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from database import init_db
from config import settings
from routers import schemas, translate


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动时初始化数据库，关闭时不做额外操作"""
    await init_db()
    yield


app = FastAPI(
    title="Text2SQL 翻译器",
    description="通过自然语言和表结构 DDL 生成 MySQL SQL 语句",
    version="1.0.0",
    lifespan=lifespan,
)

# 允许前端跨域访问（开发时前后端分离）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由（必须放在静态文件路由之前）
app.include_router(schemas.router)
app.include_router(translate.router)


@app.get("/api/health")
async def health():
    """健康检查接口"""
    return {"status": "ok"}


# ============================================================
# 前端静态文件托管（放在 API 路由之后，避免拦截 API 请求）
# ============================================================
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/")
async def serve_frontend():
    """提供前端首页"""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/{file_path:path}")
async def serve_static(file_path: str):
    """提供前端静态文件（JS/CSS/图片等），未找到时返回 index.html"""
    full_path = FRONTEND_DIR / file_path
    if full_path.is_file():
        return FileResponse(full_path)
    return FileResponse(FRONTEND_DIR / "index.html")


if __name__ == "__main__":
    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)
