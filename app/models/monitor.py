"""监控数据模型"""
from sqlalchemy import Column, BigInteger, String, Integer, Float, Boolean, DateTime, Text, func
from app.database.connection import Base


class Monitor(Base):
    """价格监控"""
    __tablename__ = "monitors"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    keyword = Column(String(100), nullable=False, comment='监控关键词')
    max_price = Column(Float, nullable=True, comment='最高价格（低于此价格才提醒）')
    enabled = Column(Boolean, default=True, comment='是否启用')
    created_at = Column(DateTime, server_default=func.now())


class MonitorAlert(Base):
    """监控命中记录"""
    __tablename__ = "monitor_alerts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    monitor_id = Column(BigInteger, nullable=False, comment='监控ID')
    product_id = Column(String(50), nullable=False, comment='商品ID')
    title = Column(String(500), nullable=False)
    price = Column(String(100))
    url = Column(String(1000))
    mall = Column(String(100), comment='商城')
    ai_analysis = Column(Text, comment='AI分析结果')
    is_read = Column(Boolean, default=False, comment='是否已读')
    created_at = Column(DateTime, server_default=func.now())
