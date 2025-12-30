"""Pydantic 数据模型"""
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class ProductBase(BaseModel):
    article_id: str
    title: str
    url: str
    pic_url: Optional[str] = None
    price: Optional[str] = None
    voted: int = 0
    comments: int = 0
    mall: Optional[str] = None
    category: Optional[str] = None
    article_time: Optional[datetime] = None


class ProductCreate(ProductBase):
    """创建商品用"""
    pass


class ProductDetail(ProductBase):
    """商品详情响应"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProductList(BaseModel):
    """商品列表响应"""
    total: int
    page: int
    page_size: int
    items: List[ProductDetail]


class CrawlerStatus(BaseModel):
    """爬虫状态"""
    is_running: bool
    last_run_time: Optional[datetime] = None
    last_run_count: int = 0
    message: str = ""


class StatsResponse(BaseModel):
    """统计信息响应"""
    total_products: int
    today_products: int
    last_update: Optional[datetime] = None
