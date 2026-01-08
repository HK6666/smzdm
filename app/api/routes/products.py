"""商品 API 路由"""
from fastapi import APIRouter, Depends, Query, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database.connection import get_db
from app.crud.product import ProductCRUD
from app.schemas.product import ProductList, ProductDetail, CrawlerStatus, StatsResponse
from app.crawler.spider import ZdmSpider
from app.crawler.targeted_spider import get_targeted_spider, TargetedSpider
from app.crawler.scheduler import AutoRefresher

router = APIRouter(prefix="/api", tags=["products"])


@router.get("/products", response_model=ProductList)
async def get_products(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="分类筛选（模糊匹配）"),
    min_voted: Optional[int] = Query(None, description="最小点值数"),
    min_comments: Optional[int] = Query(None, description="最小评论数"),
    keyword: Optional[str] = Query(None, description="标题关键词搜索"),
    sort_by: str = Query("article_time", description="排序字段"),
    sort_order: str = Query("desc", description="排序方向"),
    db: Session = Depends(get_db)
):
    """分页获取商品列表，支持过滤和排序"""
    crud = ProductCRUD(db)
    products, total = crud.get_list(
        page=page,
        page_size=page_size,
        category=category,
        keyword=keyword,
        min_voted=min_voted,
        min_comments=min_comments,
        sort_by=sort_by,
        sort_order=sort_order
    )

    return ProductList(
        total=total,
        page=page,
        page_size=page_size,
        items=products
    )


@router.get("/products/{article_id}", response_model=ProductDetail)
async def get_product(article_id: str, db: Session = Depends(get_db)):
    """获取单个商品详情"""
    crud = ProductCRUD(db)
    product = crud.get_by_article_id(article_id)
    if not product:
        raise HTTPException(status_code=404, detail="商品不存在")
    return product


@router.post("/crawler/start")
async def start_crawler(
    background_tasks: BackgroundTasks,
    max_pages: int = Query(5, ge=1, le=20, description="最大翻页数"),
    validate_expired: bool = Query(True, description="是否验证过期")
):
    """手动触发爬虫任务（后台执行）"""
    status = ZdmSpider.get_status()
    if status["is_running"]:
        return {"success": False, "message": "爬虫正在运行中，请稍后再试"}

    def run_crawler():
        spider = ZdmSpider()
        spider.crawl(max_pages=max_pages, validate_expired=validate_expired)

    background_tasks.add_task(run_crawler)
    validate_msg = "（含过期验证）" if validate_expired else "（不验证过期）"
    return {"success": True, "message": f"爬虫任务已启动，最大翻页数: {max_pages} {validate_msg}"}


@router.get("/crawler/status")
async def get_crawler_status():
    """获取爬虫运行状态"""
    return ZdmSpider.get_status()


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db: Session = Depends(get_db)):
    """获取统计信息"""
    crud = ProductCRUD(db)
    return crud.get_stats()


@router.get("/checker/status")
async def get_checker_status():
    """获取自动刷新状态"""
    refresher = AutoRefresher.get_instance()
    return refresher.get_status()


@router.post("/checker/trigger")
async def trigger_checker(background_tasks: BackgroundTasks):
    """手动触发一次刷新（爬取+检查旧数据）"""
    refresher = AutoRefresher.get_instance()
    background_tasks.add_task(refresher._refresh_once)
    return {"success": True, "message": "已触发刷新任务"}


@router.post("/cleanup")
async def cleanup_old_data(
    hours: int = Query(24, ge=1, le=168, description="清理多少小时前的数据"),
    db: Session = Depends(get_db)
):
    """手动清理旧数据"""
    crud = ProductCRUD(db)
    deleted = crud.delete_old_products(hours=hours)
    return {"success": True, "deleted": deleted, "message": f"已清理 {deleted} 条超过 {hours} 小时的数据"}


@router.post("/crawler/search")
async def search_crawler(
    background_tasks: BackgroundTasks,
    keyword: str = Query(..., min_length=1, description="搜索关键词"),
    max_pages: int = Query(3, ge=1, le=10, description="最大搜索页数")
):
    """
    定向搜索爬取 - 根据关键词搜索 SMZDM 并爬取相关商品

    搜索结果会自动匹配已设置的监控规则，命中后进行 AI 分析
    """
    if TargetedSpider.is_running():
        return {"success": False, "message": "定向爬虫正在运行中，请稍后再试", "new_count": 0, "alert_count": 0}

    # 在独立线程中运行同步代码
    import asyncio
    spider = get_targeted_spider()
    result = await asyncio.to_thread(spider.search_crawl, keyword=keyword, max_pages=max_pages)

    return result


@router.get("/crawler/search/status")
async def get_search_status():
    """获取定向搜索爬虫状态"""
    return {
        "is_running": TargetedSpider.is_running()
    }
