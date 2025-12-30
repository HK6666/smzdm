"""商品数据模型"""
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, func
from app.database.connection import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    article_id = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), nullable=False)
    pic_url = Column(String(1000))
    price = Column(String(100))
    voted = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    mall = Column(String(100))
    category = Column(String(50), index=True, comment='分类')
    article_time = Column(DateTime, index=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
