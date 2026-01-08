"""FastAPI 应用入口"""
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from contextlib import asynccontextmanager

from app.api.routes import products
from app.api.routes import monitor
from app.api.routes import cookies_config
from app.database.connection import engine, Base
from app.config import get_settings
from app.crawler.scheduler import start_auto_refresher, stop_auto_refresher

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建数据库表
    Base.metadata.create_all(bind=engine)
    logging.info("数据库表已创建")

    # 启动自动刷新（每10分钟爬取+检查）
    start_auto_refresher()
    logging.info("自动刷新已启动")

    yield

    # 关闭时清理资源
    stop_auto_refresher()
    logging.info("应用关闭")


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# 模板引擎
templates = Jinja2Templates(directory="templates")

# 注册 API 路由
app.include_router(products.router)
app.include_router(monitor.router)
app.include_router(cookies_config.router)


@app.get("/")
async def index(request: Request):
    """首页"""
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=9527, reload=True)
