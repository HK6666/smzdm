"""监控数据模型"""
from sqlalchemy import Column, BigInteger, String, Integer, Float, Boolean, DateTime, Text, func
from app.database.connection import Base


class Monitor(Base):
    """价格监控"""
    __tablename__ = "monitors"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    keyword = Column(String(100), nullable=False, comment='监控关键词')
    max_price = Column(Float, nullable=True, comment='最高价格（低于此价格才提醒）')
    preferences = Column(Text, nullable=True, comment='用户偏好（用于AI分析）')
    enabled = Column(Boolean, default=True, comment='是否启用')
    created_at = Column(DateTime, server_default=func.now())


class AlertGroup(Base):
    """告警聚合组（同一个 SKU 的多个链接聚合为一组）"""
    __tablename__ = "alert_groups"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    monitor_id = Column(BigInteger, nullable=False, comment='监控ID')
    sku_name = Column(String(200), nullable=False, comment='SKU名称（AI提取）')
    min_price = Column(Float, nullable=True, comment='最低价格')
    min_price_url = Column(String(1000), comment='最低价链接')
    min_price_mall = Column(String(100), comment='最低价商城')
    link_count = Column(Integer, default=1, comment='链接数量')
    ai_analysis = Column(Text, comment='AI分析结果')
    is_read = Column(Boolean, default=False, comment='是否已读')
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MonitorAlert(Base):
    """监控命中记录"""
    __tablename__ = "monitor_alerts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    monitor_id = Column(BigInteger, nullable=False, comment='监控ID')
    group_id = Column(BigInteger, nullable=True, comment='所属聚合组ID')
    product_id = Column(String(50), nullable=False, comment='商品ID')
    title = Column(String(500), nullable=False)
    price = Column(String(100))
    price_value = Column(Float, nullable=True, comment='价格数值（用于排序）')
    url = Column(String(1000))
    mall = Column(String(100), comment='商城')
    ai_analysis = Column(Text, comment='AI分析结果')
    is_read = Column(Boolean, default=False, comment='是否已读')
    created_at = Column(DateTime, server_default=func.now())


class SearchLog(Base):
    """搜索日志"""
    __tablename__ = "search_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    monitor_id = Column(BigInteger, nullable=True, comment='监控ID（可选，空表示手动搜索）')
    keyword = Column(String(100), nullable=False, comment='搜索关键词')
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    end_time = Column(DateTime, nullable=True, comment='结束时间')
    status = Column(String(20), nullable=False, comment='状态：running/success/failed')
    products_found = Column(Integer, default=0, comment='找到的商品数')
    alerts_created = Column(Integer, default=0, comment='创建的提醒数')
    error_message = Column(Text, comment='错误信息')
    log_content = Column(Text, comment='详细日志内容')
    created_at = Column(DateTime, server_default=func.now())
