"""
优惠过期验证器
使用 Selenium 访问详情页检查优惠是否已过期
"""
import logging
from typing import Optional, List
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from app.crawler.user_agents import get_random_ua

logger = logging.getLogger(__name__)


class ExpiredValidator:
    """优惠过期验证器"""

    # 过期标记的关键词
    EXPIRED_KEYWORDS = [
        "已过期",
        "优惠已过期",
        "已结束",
        "优惠已结束",
        "商品已下架",
        "活动已结束"
    ]

    # 过期标记的 CSS 选择器（值得买常见的过期样式）
    EXPIRED_SELECTORS = [
        ".old-price-box",        # 过期价格容器
        ".over-container",       # 过期容器
        "span.old",              # 过期文字标签
        ".icon-guoqi",           # 过期图标
        ".feed-block-expire",    # 过期区块
        ".expire-tag",           # 过期标签
        ".z-expired",            # 过期状态
        "[class*='guoqi']",      # 包含 guoqi 的类
    ]

    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None

    def _create_driver(self) -> webdriver.Chrome:
        """创建无头浏览器实例"""
        options = Options()
        options.add_argument('--headless=new')  # 新版无头模式
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument(f'--user-agent={get_random_ua()}')
        options.add_argument('--window-size=1920,1080')

        # 忽略 SSL 错误
        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--ignore-ssl-errors')
        options.add_argument('--allow-insecure-localhost')

        # 禁用 WebGL 和 GPU 相关警告
        options.add_argument('--disable-webgl')
        options.add_argument('--disable-webgl2')
        options.add_argument('--disable-software-rasterizer')
        options.add_argument('--disable-3d-apis')

        # 禁用日志输出
        options.add_argument('--log-level=3')
        options.add_argument('--silent')
        options.add_experimental_option('excludeSwitches', ['enable-logging'])

        # 禁用图片加载以加快速度
        prefs = {
            'profile.managed_default_content_settings.images': 2,
            'profile.default_content_setting_values.notifications': 2
        }
        options.add_experimental_option('prefs', prefs)
        options.add_experimental_option('excludeSwitches', ['enable-automation'])

        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(15)
        return driver

    def _ensure_driver(self):
        """确保浏览器实例存在"""
        if self.driver is None:
            self.driver = self._create_driver()

    def check_expired(self, url: str) -> bool:
        """
        检查单个优惠是否已过期

        Args:
            url: 优惠详情页 URL

        Returns:
            True 表示已过期，False 表示未过期
        """
        self._ensure_driver()

        try:
            self.driver.get(url)

            # 等待页面加载
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # 检查过期选择器
            for selector in self.EXPIRED_SELECTORS:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        logger.debug(f"发现过期标记 (selector: {selector}): {url}")
                        return True
                except Exception:
                    continue

            # 检查页面文本中的过期关键词
            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            for keyword in self.EXPIRED_KEYWORDS:
                if keyword in page_text:
                    logger.debug(f"发现过期关键词 '{keyword}': {url}")
                    return True

            return False

        except TimeoutException:
            logger.warning(f"页面加载超时: {url}")
            # 超时的情况下，保守处理，认为未过期
            return False
        except WebDriverException as e:
            logger.error(f"浏览器异常: {url}, {e}")
            return False
        except Exception as e:
            logger.error(f"验证异常: {url}, {e}")
            return False

    def batch_check(self, urls: List[str], max_check: int = 50) -> dict:
        """
        批量检查优惠是否过期

        Args:
            urls: URL 列表
            max_check: 最大检查数量（避免耗时过长）

        Returns:
            {url: is_expired} 字典
        """
        results = {}
        check_count = min(len(urls), max_check)

        logger.info(f"开始验证 {check_count} 个优惠...")

        for i, url in enumerate(urls[:max_check]):
            is_expired = self.check_expired(url)
            results[url] = is_expired

            if (i + 1) % 10 == 0:
                logger.info(f"验证进度: {i + 1}/{check_count}")

        expired_count = sum(1 for v in results.values() if v)
        logger.info(f"验证完成: {expired_count}/{check_count} 个已过期")

        return results

    def close(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
