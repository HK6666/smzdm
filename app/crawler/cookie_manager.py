"""
Selenium Cookie 管理器
- 使用无头浏览器自动获取 Cookie
- 隐藏自动化特征
- 支持 Cookie 过期自动刷新
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
import threading

from app.crawler.user_agents import get_random_ua

logger = logging.getLogger(__name__)


class CookieManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.driver: Optional[webdriver.Chrome] = None
        self.cookies: Dict[str, str] = {}
        self.expire_time: Optional[datetime] = None
        self._cookie_lock = threading.Lock()

    def _init_driver(self) -> webdriver.Chrome:
        """初始化 Chrome 驱动（隐藏自动化特征）"""
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-plugins')
        options.add_argument('--disable-images')

        # 随机 UA
        options.add_argument(f'--user-agent={get_random_ua()}')

        # 排除自动化特征
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)

        # Selenium 4.6+ 自动管理 driver，无需 webdriver-manager
        driver = webdriver.Chrome(options=options)

        # 移除 webdriver 属性
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            '''
        })

        driver.set_page_load_timeout(60)
        return driver

    def get_cookies(self) -> Dict[str, str]:
        """获取有效的 Cookie，过期则自动刷新"""
        with self._cookie_lock:
            if self._need_refresh():
                self._refresh_cookies()
            return self.cookies.copy()

    def _need_refresh(self) -> bool:
        """检查 Cookie 是否需要刷新"""
        if not self.cookies:
            return True
        if self.expire_time and datetime.now() > self.expire_time - timedelta(seconds=30):
            return True
        return False

    def _refresh_cookies(self):
        """刷新 Cookie"""
        logger.info("正在刷新 Cookie...")

        if self.driver is None:
            self.driver = self._init_driver()

        try:
            # 访问目标页面
            self.driver.get("https://faxian.smzdm.com/json_more?filter=h2s0t0f0c3&page=1")

            # 等待页面加载完成
            WebDriverWait(self.driver, 10).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )

            # 提取关键 Cookie
            self.cookies = {'x-waf-captcha-referer': ''}

            for cookie in self.driver.get_cookies():
                name = cookie.get('name')
                if name in ('__ckguid', 'w_tsfp'):
                    self.cookies[name] = cookie.get('value', '')
                    if name == 'w_tsfp' and cookie.get('expiry'):
                        self.expire_time = datetime.fromtimestamp(cookie['expiry'])

            logger.info(f"Cookie 刷新成功，过期时间: {self.expire_time}")

        except Exception as e:
            logger.error(f"Cookie 刷新失败: {e}")
            raise

    def clear_cookies(self):
        """清除 Cookie，强制下次重新获取"""
        with self._cookie_lock:
            self.cookies = {}
            self.expire_time = None
            if self.driver:
                try:
                    self.driver.delete_all_cookies()
                except Exception:
                    pass
            logger.info("Cookie 已清除")

    def close(self):
        """关闭驱动"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
            logger.info("浏览器驱动已关闭")
