"""
定向搜索爬虫
通过 Selenium 访问 SMZDM 搜索页面爬取特定关键词的商品
"""
import time
import random
import logging
import re
import threading
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import quote

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.crawler.user_agents import get_random_ua
from app.crawler.categories import detect_category
from app.crud.product import ProductCRUD
from app.crud.monitor import MonitorCRUD
from app.schemas.product import ProductCreate
from app.database.connection import SessionLocal
from app.services.ai_analyzer import get_analyzer

logger = logging.getLogger(__name__)


class TargetedSpider:
    """定向搜索爬虫（使用 Selenium）"""

    # SMZDM 搜索页面 URL
    SEARCH_URL = "https://search.smzdm.com/?c=faxian&s={keyword}&order=time&p={page}"

    MAX_RETRY = 3
    MAX_PAGES = 3  # 搜索最多爬几页

    # 爬虫状态
    _is_running = False
    _driver: Optional[webdriver.Chrome] = None
    _driver_lock = threading.Lock()

    def __init__(self):
        pass

    def _init_driver(self) -> webdriver.Chrome:
        """初始化 Chrome 驱动"""
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-plugins')
        options.add_argument(f'--user-agent={get_random_ua()}')

        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)

        driver = webdriver.Chrome(options=options)
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            '''
        })
        driver.set_page_load_timeout(60)
        return driver

    def _get_driver(self) -> webdriver.Chrome:
        """获取或创建驱动"""
        with TargetedSpider._driver_lock:
            if TargetedSpider._driver is None:
                TargetedSpider._driver = self._init_driver()
            return TargetedSpider._driver

    @classmethod
    def is_running(cls) -> bool:
        return cls._is_running

    def _fetch_search_page(self, keyword: str, page: int = 1, retry: int = None) -> List[Dict]:
        """
        使用 Selenium 获取搜索结果页面

        Args:
            keyword: 搜索关键词
            page: 页码
            retry: 重试次数

        Returns:
            商品列表
        """
        if retry is None:
            retry = self.MAX_RETRY

        try:
            driver = self._get_driver()
            url = self.SEARCH_URL.format(keyword=quote(keyword), page=page)
            logger.info(f"Selenium 访问搜索页: {url}")

            driver.get(url)

            # 等待商品列表加载
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#feed-main-list li, .feed-row-wide"))
                )
            except Exception:
                logger.warning("等待商品列表超时，尝试继续解析...")

            # 额外等待确保动态内容加载
            time.sleep(2)

            # 解析页面
            return self._parse_search_page(driver)

        except Exception as e:
            if retry > 0:
                wait_time = (self.MAX_RETRY - retry + 1) * 5
                logger.warning(f"搜索页面获取失败，等待 {wait_time} 秒后重试: {e}")
                time.sleep(wait_time)
                # 重置驱动
                self._close_driver()
                return self._fetch_search_page(keyword, page, retry - 1)

            logger.error(f"搜索页面获取失败，重试次数耗尽: {e}")
            return []

    def _close_driver(self):
        """关闭驱动"""
        with TargetedSpider._driver_lock:
            if TargetedSpider._driver:
                try:
                    TargetedSpider._driver.quit()
                except Exception:
                    pass
                TargetedSpider._driver = None

    def _parse_search_page(self, driver: webdriver.Chrome) -> List[Dict]:
        """
        从搜索结果页面解析商品信息

        Args:
            driver: Selenium 驱动

        Returns:
            商品列表
        """
        products = []

        try:
            # 尝试多种选择器找到商品卡片
            cards = driver.find_elements(By.CSS_SELECTOR, "#feed-main-list > li")
            if not cards:
                cards = driver.find_elements(By.CSS_SELECTOR, ".feed-row-wide")
            if not cards:
                cards = driver.find_elements(By.CSS_SELECTOR, "li[data-article]")

            logger.info(f"找到 {len(cards)} 个商品卡片")

            for card in cards:
                try:
                    product = {}

                    # 提取文章 ID
                    article_id = card.get_attribute("data-article")
                    if not article_id:
                        # 尝试从链接提取
                        try:
                            link = card.find_element(By.CSS_SELECTOR, "a[href*='/p/']")
                            href = link.get_attribute("href")
                            match = re.search(r'/p/(\d+)', href)
                            if match:
                                article_id = match.group(1)
                        except Exception:
                            pass

                    if not article_id:
                        continue

                    product['article_id'] = article_id

                    # 提取标题
                    try:
                        title_elem = card.find_element(By.CSS_SELECTOR, ".feed-block-title a, h5 a, .feed-nowrap a")
                        product['title'] = title_elem.text.strip() or title_elem.get_attribute("title") or ""
                    except Exception:
                        continue

                    if not product.get('title'):
                        continue

                    # 提取链接
                    try:
                        link_elem = card.find_element(By.CSS_SELECTOR, "a[href*='/p/']")
                        product['url'] = link_elem.get_attribute("href")
                    except Exception:
                        product['url'] = f"https://www.smzdm.com/p/{article_id}"

                    # 提取图片
                    try:
                        img_elem = card.find_element(By.CSS_SELECTOR, "img")
                        product['pic_url'] = img_elem.get_attribute("src") or img_elem.get_attribute("data-src") or ""
                    except Exception:
                        product['pic_url'] = ""

                    # 提取价格
                    try:
                        price_elem = card.find_element(By.CSS_SELECTOR, ".z-highlight, .feed-block-title-price, .red-price")
                        product['price'] = price_elem.text.strip()
                    except Exception:
                        product['price'] = ""

                    # 提取商城
                    try:
                        mall_elem = card.find_element(By.CSS_SELECTOR, ".feed-block-extras a, .feed-btn-mall")
                        product['mall'] = mall_elem.text.strip()
                    except Exception:
                        product['mall'] = ""

                    # 提取点值
                    try:
                        rating = card.get_attribute("data-rating")
                        if rating:
                            product['voted'] = int(rating)
                        else:
                            vote_elem = card.find_element(By.CSS_SELECTOR, ".praise-num, .z-group-data span")
                            vote_text = vote_elem.text.strip()
                            product['voted'] = int(re.sub(r'\D', '', vote_text) or 0)
                    except Exception:
                        product['voted'] = 0

                    # 提取评论数
                    try:
                        comment_elem = card.find_element(By.CSS_SELECTOR, ".comment-num, a[href*='#comments'] span")
                        comment_text = comment_elem.text.strip()
                        product['comments'] = int(re.sub(r'\D', '', comment_text) or 0)
                    except Exception:
                        product['comments'] = 0

                    products.append(product)
                    logger.debug(f"解析商品: {product['title'][:30]}...")

                except Exception as e:
                    logger.debug(f"解析单个商品失败: {e}")
                    continue

        except Exception as e:
            logger.error(f"解析搜索页面失败: {e}")

        return products

    def search_crawl(self, keyword: str, max_pages: int = None) -> Dict:
        """
        执行定向搜索爬取

        Args:
            keyword: 搜索关键词
            max_pages: 最大页数

        Returns:
            爬取结果统计
        """
        if TargetedSpider._is_running:
            logger.warning("定向爬虫正在运行中，跳过本次任务")
            return {"success": False, "message": "爬虫正在运行中", "new_count": 0, "alert_count": 0}

        TargetedSpider._is_running = True
        max_pages = max_pages or self.MAX_PAGES
        new_count = 0
        alert_count = 0

        try:
            db = SessionLocal()
            crud = ProductCRUD(db)
            monitor_crud = MonitorCRUD(db)

            existing_ids = crud.get_existing_article_ids()
            logger.info(f"开始定向搜索: {keyword}，数据库已有 {len(existing_ids)} 条记录")

            pending_products: List[ProductCreate] = []

            for page in range(1, max_pages + 1):
                logger.info(f"搜索 '{keyword}' 第 {page} 页...")

                items = self._fetch_search_page(keyword, page)
                logger.info(f"第 {page} 页获取到 {len(items)} 条结果")

                if not items:
                    break

                for item in items:
                    article_id = str(item.get('article_id', ''))
                    if not article_id or article_id in existing_ids:
                        continue

                    title = item.get('title', '')
                    category = detect_category(title)

                    product = ProductCreate(
                        article_id=article_id,
                        title=title,
                        url=item.get('url', ''),
                        pic_url=item.get('pic_url', ''),
                        price=item.get('price', ''),
                        voted=item.get('voted', 0),
                        comments=item.get('comments', 0),
                        mall=item.get('mall', ''),
                        category=category,
                        article_time=datetime.now()
                    )

                    pending_products.append(product)
                    existing_ids.add(article_id)

                # 页间延时
                sleep_time = random.uniform(1.5, 3.0)
                time.sleep(sleep_time)

            # 保存商品
            for product in pending_products:
                crud.create(product)
                new_count += 1

            db.commit()
            logger.info(f"定向搜索 '{keyword}' 完成，新增 {new_count} 条商品")

            # 检查监控匹配并调用 AI 分析
            if pending_products:
                alert_count = self._check_and_analyze(db, pending_products, monitor_crud)

            return {
                "success": True,
                "message": f"搜索完成，新增 {new_count} 条商品",
                "new_count": new_count,
                "alert_count": alert_count
            }

        except Exception as e:
            logger.error(f"定向搜索异常: {e}")
            return {"success": False, "message": str(e), "new_count": 0, "alert_count": 0}
        finally:
            TargetedSpider._is_running = False
            if 'db' in locals():
                db.close()

    def _check_and_analyze(self, db, products: List[ProductCreate], monitor_crud: MonitorCRUD) -> int:
        """检查商品是否匹配监控条件，并进行 AI 分析"""
        monitors = monitor_crud.get_monitors(enabled_only=True)

        if not monitors:
            return 0

        analyzer = get_analyzer()
        alert_count = 0

        for product in products:
            matched = monitor_crud.check_product_match(
                title=product.title,
                price_str=product.price,
                monitors=monitors
            )

            for monitor in matched:
                # 调用 AI 分析
                ai_result = analyzer.analyze(
                    title=product.title,
                    price=product.price,
                    mall=product.mall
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
                logger.info(f"监控命中 [{monitor.keyword}]: {product.title[:30]}...")
                if ai_analysis:
                    logger.info(f"AI 分析: {ai_analysis[:50]}...")

        if alert_count > 0:
            logger.info(f"本次定向搜索共 {alert_count} 条监控命中")

        return alert_count


# 单例
_targeted_spider: Optional[TargetedSpider] = None


def get_targeted_spider() -> TargetedSpider:
    global _targeted_spider
    if _targeted_spider is None:
        _targeted_spider = TargetedSpider()
    return _targeted_spider
