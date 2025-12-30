"""监控 CRUD 操作"""
import re
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.monitor import Monitor, MonitorAlert


class MonitorCRUD:
    def __init__(self, db: Session):
        self.db = db

    def create_monitor(self, keyword: str, max_price: Optional[float] = None) -> Monitor:
        """创建监控"""
        monitor = Monitor(keyword=keyword, max_price=max_price)
        self.db.add(monitor)
        self.db.commit()
        self.db.refresh(monitor)
        return monitor

    def get_monitors(self, enabled_only: bool = True) -> List[Monitor]:
        """获取监控列表"""
        query = self.db.query(Monitor)
        if enabled_only:
            query = query.filter(Monitor.enabled == True)
        return query.order_by(desc(Monitor.created_at)).all()

    def get_monitor(self, monitor_id: int) -> Optional[Monitor]:
        """获取单个监控"""
        return self.db.query(Monitor).filter(Monitor.id == monitor_id).first()

    def delete_monitor(self, monitor_id: int) -> bool:
        """删除监控"""
        monitor = self.get_monitor(monitor_id)
        if monitor:
            self.db.delete(monitor)
            self.db.commit()
            return True
        return False

    def toggle_monitor(self, monitor_id: int) -> Optional[Monitor]:
        """切换监控启用状态"""
        monitor = self.get_monitor(monitor_id)
        if monitor:
            monitor.enabled = not monitor.enabled
            self.db.commit()
            return monitor
        return None

    def create_alert(self, monitor_id: int, product_id: str, title: str, price: str, url: str, mall: str = "", ai_analysis: str = "") -> MonitorAlert:
        """创建提醒记录"""
        alert = MonitorAlert(
            monitor_id=monitor_id,
            product_id=product_id,
            title=title,
            price=price,
            url=url,
            mall=mall,
            ai_analysis=ai_analysis
        )
        self.db.add(alert)
        self.db.commit()
        return alert

    def get_alerts(self, unread_only: bool = False, limit: int = 50) -> List[MonitorAlert]:
        """获取提醒列表"""
        query = self.db.query(MonitorAlert)
        if unread_only:
            query = query.filter(MonitorAlert.is_read == False)
        return query.order_by(desc(MonitorAlert.created_at)).limit(limit).all()

    def get_unread_count(self) -> int:
        """获取未读提醒数量"""
        return self.db.query(MonitorAlert).filter(MonitorAlert.is_read == False).count()

    def mark_as_read(self, alert_id: int) -> bool:
        """标记为已读"""
        alert = self.db.query(MonitorAlert).filter(MonitorAlert.id == alert_id).first()
        if alert:
            alert.is_read = True
            self.db.commit()
            return True
        return False

    def mark_all_as_read(self) -> int:
        """全部标记为已读"""
        count = self.db.query(MonitorAlert).filter(
            MonitorAlert.is_read == False
        ).update({"is_read": True})
        self.db.commit()
        return count

    def check_product_match(self, title: str, price_str: str, monitors: List[Monitor]) -> List[Monitor]:
        """检查商品是否匹配监控条件"""
        matched = []

        # 解析价格
        price_value = self._parse_price(price_str)

        for monitor in monitors:
            # 检查关键词
            if monitor.keyword.lower() not in title.lower():
                continue

            # 检查价格（如果设置了最高价）
            if monitor.max_price and price_value:
                if price_value > monitor.max_price:
                    continue

            matched.append(monitor)

        return matched

    def _parse_price(self, price_str: str) -> Optional[float]:
        """解析价格字符串"""
        if not price_str:
            return None
        # 提取数字
        match = re.search(r'[\d.]+', price_str)
        if match:
            try:
                return float(match.group())
            except ValueError:
                return None
        return None
