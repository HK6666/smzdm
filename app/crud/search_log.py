"""搜索日志 CRUD 操作"""
import logging
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.monitor import SearchLog

logger = logging.getLogger(__name__)


class SearchLogCRUD:
    def __init__(self, db: Session):
        self.db = db

    def create_search_log(
        self,
        keyword: str,
        monitor_id: Optional[int] = None
    ) -> SearchLog:
        """创建搜索日志记录"""
        log = SearchLog(
            keyword=keyword,
            monitor_id=monitor_id,
            start_time=datetime.now(),
            status="running",
            products_found=0,
            alerts_created=0
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        logger.info(f"创建搜索日志: ID={log.id}, keyword={keyword}")
        return log

    def update_search_log(
        self,
        log_id: int,
        status: str,
        products_found: int = 0,
        alerts_created: int = 0,
        error_message: str = None,
        log_content: str = None
    ) -> Optional[SearchLog]:
        """更新搜索日志"""
        log = self.db.query(SearchLog).filter(SearchLog.id == log_id).first()
        if log:
            log.status = status
            log.end_time = datetime.now()
            log.products_found = products_found
            log.alerts_created = alerts_created
            if error_message:
                log.error_message = error_message
            if log_content:
                log.log_content = log_content
            self.db.commit()
            logger.info(f"更新搜索日志: ID={log_id}, status={status}, products={products_found}, alerts={alerts_created}")
            return log
        return None

    def append_log(self, log_id: int, message: str):
        """追加日志内容"""
        log = self.db.query(SearchLog).filter(SearchLog.id == log_id).first()
        if log:
            timestamp = datetime.now().strftime("%H:%M:%S")
            if not log.log_content:
                log.log_content = ""
            log.log_content += f"[{timestamp}] {message}\n"
            self.db.commit()

    def get_search_logs(
        self,
        monitor_id: Optional[int] = None,
        limit: int = 50
    ) -> List[SearchLog]:
        """获取搜索日志列表"""
        query = self.db.query(SearchLog)
        if monitor_id:
            query = query.filter(SearchLog.monitor_id == monitor_id)
        return query.order_by(desc(SearchLog.created_at)).limit(limit).all()

    def get_search_log(self, log_id: int) -> Optional[SearchLog]:
        """获取单个搜索日志"""
        return self.db.query(SearchLog).filter(SearchLog.id == log_id).first()

    def get_latest_by_monitor(self, monitor_id: int) -> Optional[SearchLog]:
        """获取某个监控的最新搜索日志"""
        return self.db.query(SearchLog).filter(
            SearchLog.monitor_id == monitor_id
        ).order_by(desc(SearchLog.created_at)).first()
