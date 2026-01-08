"""
什么值得买爬虫主逻辑
- 翻页爬取
- 反爬策略：随机 UA、递增延时、自动重试
- 数据解析与去重存储
- 过期验证
"""
import time
import random
import logging
from datetime import datetime
from typing import List, Dict, Optional
import requests
from requests.exceptions import RequestException

from app.crawler.cookie_manager import CookieManager
from app.crawler.user_agents import get_random_ua
from app.crawler.categories import detect_category
from app.crawler.validator import ExpiredValidator
from app.crud.product import ProductCRUD
from app.crud.monitor import MonitorCRUD
from app.schemas.product import ProductCreate
from app.database.connection import SessionLocal
from app.services.ai_analyzer import get_analyzer
from app.crawler.targeted_spider import get_targeted_spider

logger = logging.getLogger(__name__)


class ZdmSpider:
    # API 地址列表（全分类热门）
    API_URLS = [
        "https://faxian.smzdm.com/json_more?filter=h2s0t0f0c0&page=",  # 24h 全部
        "https://faxian.smzdm.com/json_more?filter=h3s0t0f0c0&page=",  # 3d 全部
    ]

    MAX_RETRY = 3

    # 爬虫状态
    _is_running = False
    _last_run_time: Optional[datetime] = None
    _last_run_count = 0

    def __init__(self):
        self.cookie_manager = CookieManager()

    @classmethod
    def get_status(cls) -> dict:
        """获取爬虫状态"""
        return {
            "is_running": cls._is_running,
            "last_run_time": cls._last_run_time,
            "last_run_count": cls._last_run_count,
            "message": "运行中" if cls._is_running else "空闲"
        }

    def _build_headers(self) -> Dict[str, str]:
        """构建请求头"""
        return {
            'User-Agent': get_random_ua(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'X-Requested-With': 'XMLHttpRequest',
            'Connection': 'keep-alive',
            'Referer': 'https://faxian.smzdm.com/'
        }

    def _parse_number(self, value) -> int:
        """解析数字（处理 k、w 后缀）"""
        if not value:
            return 0
        value = str(value).strip().lower()
        try:
            if value.endswith('k'):
                return int(float(value[:-1]) * 1000)
            elif value.endswith('w'):
                return int(float(value[:-1]) * 10000)
            return int(float(value))
        except (ValueError, TypeError):
            return 0

    def _fetch_page(self, url: str, retry: int = None) -> List[Dict]:
        """获取单页数据（带重试机制）"""
        if retry is None:
            retry = self.MAX_RETRY

        try:
            cookies = self.cookie_manager.get_cookies()
            headers = self._build_headers()

            response = requests.get(
                url,
                headers=headers,
                cookies=cookies,
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            return data if isinstance(data, list) else []

        except (RequestException, ValueError) as e:
            if retry > 0:
                wait_minutes = self.MAX_RETRY - retry + 1
                logger.warning(f"请求失败，等待 {wait_minutes} 分钟后重试，剩余重试次数: {retry}")
                time.sleep(wait_minutes * 60)

                self.cookie_manager.clear_cookies()
                return self._fetch_page(url, retry - 1)

            logger.error(f"请求失败，重试次数耗尽: {e}")
            raise

    def _parse_item(self, item: Dict) -> ProductCreate:
        """解析单条数据"""
        timesort = item.get('timesort', '')
        article_time = None
        if timesort:
            try:
                timestamp = int(str(timesort))
                article_time = datetime.fromtimestamp(timestamp)
            except (ValueError, TypeError):
                pass

        title = item.get('article_title', '')
        # 根据标题关键词判断分类
        category = detect_category(title)

        return ProductCreate(
            article_id=str(item.get('article_id', '')),
            title=title,
            url=item.get('article_url', ''),
            pic_url=item.get('article_pic_url', ''),
            price=item.get('article_price', ''),
            voted=self._parse_number(item.get('article_rating', 0)),
            comments=self._parse_number(item.get('article_comment', 0)),
            mall=item.get('article_mall', ''),
            category=category,
            article_time=article_time
        )

    def crawl(self, max_pages: int = 10, validate_expired: bool = True) -> int:
        """
        执行爬取任务

        Args:
            max_pages: 最大翻页数
            validate_expired: 是否验证新数据过期（默认开启）

        Returns:
            新增数据条数
        """
        if ZdmSpider._is_running:
            logger.warning("爬虫正在运行中，跳过本次任务")
            return 0

        ZdmSpider._is_running = True
        new_count = 0
        validator = None

        try:
            db = SessionLocal()
            crud = ProductCRUD(db)

            existing_ids = crud.get_existing_article_ids()
            logger.info(f"数据库中已有 {len(existing_ids)} 条记录")

            # 收集待验证的商品
            pending_products: List[ProductCreate] = []

            for api_url in self.API_URLS:
                interval = 1000

                for page in range(1, max_pages + 1):
                    url = f"{api_url}{page}"
                    logger.info(f"正在爬取: {url}")

                    try:
                        items = self._fetch_page(url)

                        for item in items:
                            product = self._parse_item(item)

                            if product.article_id in existing_ids:
                                continue

                            if product.price and '前' in product.price:
                                continue

                            pending_products.append(product)
                            existing_ids.add(product.article_id)

                        logger.info(f"第 {page} 页完成，本页: {len(items)} 条")

                        sleep_time = random.randint(interval, interval + 1000) / 1000
                        time.sleep(sleep_time)
                        interval += page * 50

                    except Exception as e:
                        logger.error(f"爬取第 {page} 页失败: {e}")
                        break

            # 验证新数据
            if validate_expired and pending_products:
                logger.info(f"开始验证 {len(pending_products)} 个新优惠...")
                validator = ExpiredValidator()

                valid_products = []
                for i, product in enumerate(pending_products):
                    try:
                        is_expired = validator.check_expired(product.url)
                        if not is_expired:
                            valid_products.append(product)
                        else:
                            logger.info(f"跳过已过期: {product.title[:30]}...")

                        if (i + 1) % 10 == 0:
                            logger.info(f"验证进度: {i + 1}/{len(pending_products)}")

                        time.sleep(random.uniform(0.5, 1.5))

                    except Exception as e:
                        logger.warning(f"验证失败，保留商品: {e}")
                        valid_products.append(product)

                logger.info(f"验证完成: {len(pending_products)} -> {len(valid_products)}")
                pending_products = valid_products

            # 保存有效商品
            for product in pending_products:
                crud.create(product)
                new_count += 1

            db.commit()

            # 检查监控匹配
            if pending_products:
                self._check_monitors(db, pending_products)

        except Exception as e:
            logger.error(f"爬虫任务异常: {e}")
            raise
        finally:
            ZdmSpider._is_running = False
            ZdmSpider._last_run_time = datetime.now()
            ZdmSpider._last_run_count = new_count
            if validator:
                validator.close()
            if 'db' in locals():
                db.close()

        logger.info(f"爬虫任务完成，新增 {new_count} 条数据")
        return new_count

    def _check_monitors(self, db, products: List[ProductCreate]):
        """检查商品是否匹配监控条件（含评论抓取用于 AI 分析）"""
        monitor_crud = MonitorCRUD(db)
        monitors = monitor_crud.get_monitors(enabled_only=True)

        if not monitors:
            return

        analyzer = get_analyzer()
        targeted_spider = get_targeted_spider()
        alert_count = 0

        for product in products:
            matched = monitor_crud.check_product_match(
                title=product.title,
                price_str=product.price,
                monitors=monitors
            )

            for monitor in matched:
                # 抓取评论作为额外信息
                comments = ""
                if product.url:
                    try:
                        comments = targeted_spider._fetch_comments(product.url)
                        if comments:
                            logger.info(f"获取到评论用于AI分析: {len(comments)} 字符")
                    except Exception as e:
                        logger.warning(f"获取评论失败: {e}")

                # 调用 AI 分析（传入评论作为额外信息）
                extra_info = f"网友评论:\n{comments}" if comments else ""
                ai_result = analyzer.analyze(
                    title=product.title,
                    price=product.price,
                    mall=product.mall,
                    extra_info=extra_info
                )
                ai_analysis = ai_result.get("analysis", "") if ai_result else ""

                monitor_crud.create_alert(
                    monitor_id=monitor.id,
                    product_id=product.article_id,
                    title=product.title,
                    price=product.price,
                    url=product.url,
                    mall=product.mall,
                    ai_analysis=ai_analysis
                )
                alert_count += 1
                logger.info(f"监控命中 [{monitor.keyword}]: {product.title[:30]}... {product.price}")
                if ai_analysis:
                    logger.info(f"AI 分析: {ai_analysis[:50]}...")

        if alert_count > 0:
            logger.info(f"本次共 {alert_count} 条监控命中")
