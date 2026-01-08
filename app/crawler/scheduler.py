"""
后台定时任务
- 每隔10分钟：爬取新数据 + 检查旧数据是否过期
- 每隔30分钟：对所有启用的监控关键词进行定向搜索
"""
import threading
import time
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class AutoRefresher:
    """自动刷新器"""

    _instance: Optional['AutoRefresher'] = None
    _lock = threading.Lock()

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._interval = 10 * 60  # 10分钟 - 全量刷新间隔
        self._monitor_interval = 30 * 60  # 30分钟 - 定向搜索间隔
        self._last_refresh: Optional[datetime] = None
        self._last_monitor_search: Optional[datetime] = None
        self._monitor_search_counter = 0  # 用于计算定向搜索时机

    @classmethod
    def get_instance(cls) -> 'AutoRefresher':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "interval_minutes": self._interval // 60,
            "monitor_interval_minutes": self._monitor_interval // 60,
            "last_refresh": self._last_refresh,
            "last_monitor_search": self._last_monitor_search
        }

    def _refresh_once(self):
        """执行一次刷新：清理旧数据 + 爬取新数据"""
        from app.crawler.spider import ZdmSpider
        from app.crud.product import ProductCRUD
        from app.database.connection import SessionLocal

        spider = ZdmSpider()

        # 检查是否正在运行
        if spider.get_status()["is_running"]:
            logger.info("爬虫正在运行，跳过本次刷新")
            return

        try:
            logger.info("=== 开始自动刷新 ===")

            # 1. 清理超过24小时的旧数据
            db = SessionLocal()
            crud = ProductCRUD(db)
            deleted = crud.delete_old_products(hours=24)
            db.close()
            if deleted > 0:
                logger.info(f"已清理 {deleted} 条过期旧数据")

            # 2. 爬取新数据（含验证）
            new_count = spider.crawl(max_pages=5, validate_expired=True)

            self._last_refresh = datetime.now()
            logger.info(f"=== 自动刷新完成，新增 {new_count} 条 ===")

        except Exception as e:
            logger.error(f"自动刷新异常: {e}")

    def _search_monitors(self):
        """对所有启用的监控关键词进行定向搜索"""
        from app.crawler.targeted_spider import get_targeted_spider, TargetedSpider
        from app.crud.monitor import MonitorCRUD
        from app.database.connection import SessionLocal

        if TargetedSpider.is_running():
            logger.info("定向爬虫正在运行，跳过本次监控搜索")
            return

        try:
            logger.info("=== 开始监控定向搜索 ===")

            db = SessionLocal()
            monitor_crud = MonitorCRUD(db)
            monitors = monitor_crud.get_monitors(enabled_only=True)
            db.close()

            if not monitors:
                logger.info("没有启用的监控，跳过定向搜索")
                return

            spider = get_targeted_spider()
            total_new = 0
            total_alerts = 0

            for monitor in monitors:
                logger.info(f"定向搜索监控关键词: {monitor.keyword}")
                result = spider.search_crawl(keyword=monitor.keyword, max_pages=2, monitor_id=monitor.id)

                if result.get("success"):
                    total_new += result.get("new_count", 0)
                    total_alerts += result.get("alert_count", 0)

                # 每个关键词之间间隔一段时间
                time.sleep(5)

            self._last_monitor_search = datetime.now()
            logger.info(f"=== 监控定向搜索完成，新增 {total_new} 条，命中 {total_alerts} 条 ===")

        except Exception as e:
            logger.error(f"监控定向搜索异常: {e}")

    def _run_loop(self):
        """后台循环"""
        logger.info(f"自动刷新已启动，全量刷新间隔 {self._interval // 60} 分钟，监控搜索间隔 {self._monitor_interval // 60} 分钟")

        while self._running:
            try:
                # 执行全量刷新
                self._refresh_once()

                # 每3次全量刷新后执行一次监控定向搜索（约30分钟）
                self._monitor_search_counter += 1
                if self._monitor_search_counter >= 3:
                    self._search_monitors()
                    self._monitor_search_counter = 0

            except Exception as e:
                logger.error(f"刷新循环异常: {e}")

            # 等待下一次
            for _ in range(self._interval):
                if not self._running:
                    break
                time.sleep(1)

        logger.info("自动刷新已停止")

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def trigger_monitor_search(self):
        """手动触发一次监控定向搜索"""
        threading.Thread(target=self._search_monitors, daemon=True).start()


def start_auto_refresher():
    """启动自动刷新"""
    refresher = AutoRefresher.get_instance()
    refresher.start()
    return refresher


def stop_auto_refresher():
    """停止自动刷新"""
    refresher = AutoRefresher.get_instance()
    refresher.stop()
