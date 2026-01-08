"""
定向搜索爬虫
通过 Playwright 访问 SMZDM 搜索页面爬取特定关键词的商品
"""
import time
import random
import logging
import re
import threading
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import quote

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page, Playwright

from app.crawler.user_agents import get_random_ua
from app.crawler.categories import detect_category
from app.crawler.cookie_loader import load_cookies_from_file, add_cookies_to_context
from app.crud.product import ProductCRUD
from app.crud.monitor import MonitorCRUD
from app.crud.search_log import SearchLogCRUD
from app.schemas.product import ProductCreate
from app.database.connection import SessionLocal
from app.services.ai_analyzer import get_analyzer
from app.config import get_settings

logger = logging.getLogger(__name__)


class TargetedSpider:
    """定向搜索爬虫（使用 Playwright）"""

    # SMZDM 搜索页面 URL
    SEARCH_URL = "https://search.smzdm.com/?c=faxian&s={keyword}&order=time&p={page}"

    MAX_RETRY = 3
    MAX_PAGES = 3  # 搜索最多爬几页
    MAX_COMMENTS = 10  # 最多抓取几条评论

    # 爬虫状态
    _is_running = False
    _playwright: Optional[Playwright] = None
    _browser: Optional[Browser] = None
    _context: Optional[BrowserContext] = None
    _page: Optional[Page] = None
    _lock = threading.Lock()

    def __init__(self):
        pass

    def _init_browser(self) -> Page:
        """初始化 Playwright 浏览器（增强反检测版本）"""
        TargetedSpider._playwright = sync_playwright().start()
        TargetedSpider._browser = TargetedSpider._playwright.chromium.launch(
            headless=True,  # 无头模式
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-images',  # 不加载图片加速
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
                '--disable-site-isolation-trials',
                '--exclude-switches=enable-automation',
                '--disable-infobars',
                '--disable-notifications',
                '--window-size=1920,1080',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-background-networking',
                '--disable-breakpad',
                '--disable-component-extensions-with-background-pages',
                '--disable-extensions-http-throttling',
                '--disable-features=TranslateUI,BlinkGenPropertyTrees',
                '--disable-ipc-flooding-protection',
                '--disable-hang-monitor',
                '--disable-popup-blocking',
                '--disable-prompt-on-repost',
                '--disable-sync',
                '--force-color-profile=srgb',
                '--metrics-recording-only',
                '--safebrowsing-disable-auto-update',
                '--enable-features=NetworkService,NetworkServiceInProcess',
                '--no-first-run',
                '--no-default-browser-check',
                '--password-store=basic',
                '--use-mock-keychain',
                '--lang=zh-CN',
            ]
        )

        TargetedSpider._context = TargetedSpider._browser.new_context(
            user_agent=get_random_ua(),
            viewport={'width': 1920, 'height': 1080},
            java_script_enabled=True,
            locale='zh-CN',
            timezone_id='Asia/Shanghai',
            geolocation={'latitude': 31.2304, 'longitude': 121.4737},  # 上海
            permissions=['geolocation'],
            color_scheme='light',
            device_scale_factor=1,
            # 添加额外 HTTP 头
            extra_http_headers={
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Cache-Control': 'max-age=0',
                'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Upgrade-Insecure-Requests': '1',
            }
        )

        # 注入强化的反检测脚本（15层伪装）
        TargetedSpider._context.add_init_script("""
            // 1. 隐藏 webdriver 标志
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });

            // 2. 伪装 plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [
                    {
                        0: {type: "application/x-google-chrome-pdf", suffixes: "pdf", description: "Portable Document Format"},
                        description: "Portable Document Format",
                        filename: "internal-pdf-viewer",
                        length: 1,
                        name: "Chrome PDF Plugin"
                    },
                    {
                        0: {type: "application/pdf", suffixes: "pdf", description: ""},
                        description: "",
                        filename: "mhjfbmdgcfjbbpaeojofohoefgiehjai",
                        length: 1,
                        name: "Chrome PDF Viewer"
                    },
                    {
                        0: {type: "application/x-nacl", suffixes: "", description: "Native Client Executable"},
                        1: {type: "application/x-pnacl", suffixes: "", description: "Portable Native Client Executable"},
                        description: "",
                        filename: "internal-nacl-plugin",
                        length: 2,
                        name: "Native Client"
                    }
                ]
            });

            // 3. 伪装 languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['zh-CN', 'zh', 'en-US', 'en']
            });

            // 4. 添加 Chrome 对象
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };

            // 5. 伪装 permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );

            // 6. 隐藏自动化相关属性
            delete navigator.__proto__.webdriver;

            // 7. 伪装 connection
            navigator.connection = {
                effectiveType: '4g',
                rtt: 50,
                downlink: 10,
                saveData: false
            };

            // 8. 伪装 deviceMemory
            Object.defineProperty(navigator, 'deviceMemory', {
                get: () => 8
            });

            // 9. 伪装 hardwareConcurrency
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8
            });

            // 10. 伪装 maxTouchPoints
            Object.defineProperty(navigator, 'maxTouchPoints', {
                get: () => 0
            });

            // 11. 覆盖 Playwright 检测
            window.navigator.webdriver = undefined;

            // 12. 伪装 Notification
            Notification.permission = 'default';

            // 13. 伪装 screen
            Object.defineProperty(screen, 'availHeight', { get: () => 1040 });
            Object.defineProperty(screen, 'availWidth', { get: () => 1920 });
            Object.defineProperty(screen, 'height', { get: () => 1080 });
            Object.defineProperty(screen, 'width', { get: () => 1920 });

            // 14. WebGL 指纹伪装
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel Iris OpenGL Engine';
                }
                return getParameter.call(this, parameter);
            };

            // 15. Canvas 指纹添加噪声
            const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function(type) {
                if (type === 'image/png') {
                    const context = this.getContext('2d');
                    const imageData = context.getImageData(0, 0, this.width, this.height);
                    for (let i = 0; i < imageData.data.length; i += 4) {
                        imageData.data[i] = imageData.data[i] + Math.floor(Math.random() * 10) - 5;
                    }
                    context.putImageData(imageData, 0, 0);
                }
                return originalToDataURL.apply(this, arguments);
            };
        """)

        TargetedSpider._page = TargetedSpider._context.new_page()
        TargetedSpider._page.set_default_timeout(60000)

        # 尝试加载 cookies
        try:
            cookies = load_cookies_from_file("smzdm_cookies.json")
            if cookies:
                add_cookies_to_context(TargetedSpider._context, cookies)
                logger.info(f"成功加载 {len(cookies)} 条 cookies")
        except Exception as e:
            logger.debug(f"加载 cookies 失败（可忽略）: {e}")

        return TargetedSpider._page

    def _get_page(self) -> Page:
        """获取或创建页面"""
        with TargetedSpider._lock:
            # 检查浏览器是否还可用
            if TargetedSpider._page is not None:
                try:
                    # 测试页面是否还活着
                    TargetedSpider._page.evaluate("1+1")
                    return TargetedSpider._page
                except Exception:
                    logger.warning("浏览器连接已断开，重新初始化...")
                    self._close_browser()

            # 创建新浏览器
            return self._init_browser()

    @classmethod
    def is_running(cls) -> bool:
        return cls._is_running

    def _fetch_search_page(self, keyword: str, page: int = 1, retry: int = None) -> List[Dict]:
        """
        使用 Playwright 获取搜索结果页面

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
            browser_page = self._get_page()
            url = self.SEARCH_URL.format(keyword=quote(keyword), page=page)
            logger.info(f"Playwright 访问搜索页: {url}")

            browser_page.goto(url, wait_until='domcontentloaded', timeout=30000)

            # 等待商品列表加载
            try:
                browser_page.wait_for_selector(
                    "#feed-main-list li, .feed-row-wide",
                    timeout=15000
                )
            except Exception:
                logger.warning("等待商品列表超时，尝试继续解析...")

            # 额外等待确保动态内容加载
            time.sleep(2)

            # 解析页面
            return self._parse_search_page(browser_page)

        except Exception as e:
            error_msg = str(e)
            # 检测是否是连接错误
            is_connection_error = any(keyword in error_msg.lower() for keyword in [
                'connection', 'refused', 'reset', 'broken', 'target computer'
            ])

            if retry > 0:
                wait_time = (self.MAX_RETRY - retry + 1) * 5
                logger.warning(f"搜索页面获取失败 (retry={retry}): {e}")

                if is_connection_error:
                    logger.warning("检测到连接错误，强制关闭浏览器...")
                    self._close_browser()

                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)

                return self._fetch_search_page(keyword, page, retry - 1)

            logger.error(f"搜索页面获取失败，重试次数耗尽: {e}")
            return []

    def _close_browser(self):
        """关闭浏览器"""
        with TargetedSpider._lock:
            if TargetedSpider._page:
                try:
                    TargetedSpider._page.close()
                except Exception:
                    pass
                TargetedSpider._page = None

            if TargetedSpider._context:
                try:
                    TargetedSpider._context.close()
                except Exception:
                    pass
                TargetedSpider._context = None

            if TargetedSpider._browser:
                try:
                    TargetedSpider._browser.close()
                except Exception:
                    pass
                TargetedSpider._browser = None

            if TargetedSpider._playwright:
                try:
                    TargetedSpider._playwright.stop()
                except Exception:
                    pass
                TargetedSpider._playwright = None

    def _parse_search_page(self, page: Page) -> List[Dict]:
        """
        从搜索结果页面解析商品信息

        Args:
            page: Playwright 页面

        Returns:
            商品列表
        """
        products = []

        try:
            # 尝试多种选择器找到商品卡片
            cards = page.locator("#feed-main-list > li").all()
            if not cards:
                cards = page.locator(".feed-row-wide").all()
            if not cards:
                cards = page.locator("li[data-article]").all()

            logger.info(f"找到 {len(cards)} 个商品卡片")

            # 详细统计
            stats = {
                'total': len(cards),
                'no_article_id': 0,
                'no_title': 0,
                'parsed': 0,
                'failed': 0
            }

            for card in cards:
                try:
                    product = {}

                    # 提取文章 ID
                    article_id = card.get_attribute("data-article")
                    if not article_id:
                        # 尝试从链接提取
                        try:
                            link = card.locator("a[href*='/p/']").first
                            href = link.get_attribute("href")
                            if href:
                                match = re.search(r'/p/(\d+)', href)
                                if match:
                                    article_id = match.group(1)
                        except Exception:
                            pass

                    if not article_id:
                        stats['no_article_id'] += 1
                        logger.debug(f"跳过：无 article_id")
                        continue

                    product['article_id'] = article_id

                    # 提取标题
                    try:
                        title_elem = card.locator(".feed-block-title a, h5 a, .feed-nowrap a").first
                        product['title'] = title_elem.text_content().strip() or title_elem.get_attribute("title") or ""
                    except Exception:
                        logger.debug(f"跳过：标题提取失败")
                        continue

                    if not product.get('title'):
                        stats['no_title'] += 1
                        logger.debug(f"跳过：标题为空")
                        continue

                    # 提取链接
                    try:
                        link_elem = card.locator("a[href*='/p/']").first
                        product['url'] = link_elem.get_attribute("href")
                    except Exception:
                        product['url'] = f"https://www.smzdm.com/p/{article_id}"

                    # 提取图片
                    try:
                        img_elem = card.locator("img").first
                        product['pic_url'] = img_elem.get_attribute("src") or img_elem.get_attribute("data-src") or ""
                    except Exception:
                        product['pic_url'] = ""

                    # 提取价格
                    try:
                        price_elem = card.locator(".z-highlight, .feed-block-title-price, .red-price").first
                        product['price'] = price_elem.text_content().strip()
                    except Exception:
                        product['price'] = ""

                    # 提取商城
                    try:
                        mall_elem = card.locator(".feed-block-extras a, .feed-btn-mall").first
                        product['mall'] = mall_elem.text_content().strip()
                    except Exception:
                        product['mall'] = ""

                    # 提取点值
                    try:
                        rating = card.get_attribute("data-rating")
                        if rating:
                            product['voted'] = int(rating)
                        else:
                            vote_elem = card.locator(".praise-num, .z-group-data span").first
                            vote_text = vote_elem.text_content().strip()
                            product['voted'] = int(re.sub(r'\D', '', vote_text) or 0)
                    except Exception:
                        product['voted'] = 0

                    # 提取评论数
                    try:
                        comment_elem = card.locator(".comment-num, a[href*='#comments'] span").first
                        comment_text = comment_elem.text_content().strip()
                        product['comments'] = int(re.sub(r'\D', '', comment_text) or 0)
                    except Exception:
                        product['comments'] = 0

                    products.append(product)
                    stats['parsed'] += 1
                    logger.info(f"✅ 解析成功: {product['title'][:40]}... (ID: {article_id})")

                except Exception as e:
                    stats['failed'] += 1
                    logger.debug(f"❌ 解析单个商品失败: {e}")
                    continue

            # 输出统计信息
            logger.info(f"解析统计: 总计={stats['total']}, 成功={stats['parsed']}, "
                       f"无ID={stats['no_article_id']}, 无标题={stats['no_title']}, "
                       f"失败={stats['failed']}")

        except Exception as e:
            logger.error(f"解析搜索页面失败: {e}")

        return products

    def _fetch_comments(self, url: str) -> str:
        """
        抓取商品详情页的网友评论（增强反检测版本）

        Args:
            url: 商品详情页URL

        Returns:
            评论文本，多条评论用换行分隔
        """
        try:
            browser_page = self._get_page()
            logger.info(f"抓取评论: {url}")

            # 随机延迟模拟人类行为
            time.sleep(random.uniform(2, 3))

            # 直接访问详情页（不使用渐进式访问，避免触发会话追踪）
            browser_page.goto(url, wait_until='domcontentloaded', timeout=60000)

            # 随机等待页面加载
            time.sleep(random.uniform(3, 5))

            # 检测是否有验证码（更精确的检测）
            page_content = browser_page.content()

            # 真正的验证码页面特征
            true_captcha_indicators = [
                "访问异常",  # SMZDM 的限制提示
                "访问过于频繁",
                "人机验证",
                "请稍后再试",
                "系统繁忙",
                "滑动验证",
                "点击验证",
            ]

            # 排除的正常页面词汇（这些词汇在正常页面也会出现）
            normal_page_keywords = [
                "验证码",
                "手机验证",
                "身份验证",
                "邮箱验证",
            ]

            captcha_found = False
            for indicator in true_captcha_indicators:
                if indicator in page_content:
                    logger.warning(f"检测到真正的验证码 '{indicator}'，跳过评论抓取: {url}")
                    captcha_found = True
                    break

            if captcha_found:
                # 保存截图用于分析
                try:
                    screenshot_path = f"captcha_screenshot_{time.time()}.png"
                    browser_page.screenshot(path=screenshot_path)
                    logger.info(f"验证码截图已保存: {screenshot_path}")
                except:
                    pass
                return ""

            # 模拟人类滚动行为（平滑滚动 + 随机位置）
            try:
                # 先滚到中间位置
                browser_page.evaluate("""
                    window.scrollTo({
                        top: document.body.scrollHeight / 3,
                        behavior: 'smooth'
                    });
                """)
                time.sleep(random.uniform(1, 2))

                # 再滚到评论区域
                browser_page.evaluate("""
                    window.scrollTo({
                        top: document.body.scrollHeight * 0.6,
                        behavior: 'smooth'
                    });
                """)
                time.sleep(random.uniform(1.5, 2.5))

                # 最后滚到底部触发加载
                browser_page.evaluate("""
                    window.scrollTo({
                        top: document.body.scrollHeight,
                        behavior: 'smooth'
                    });
                """)
                time.sleep(random.uniform(2, 3))
            except Exception as e:
                logger.debug(f"滚动失败: {e}")
                time.sleep(2)

            # 保存页面 HTML 用于调试（仅首次）
            if not hasattr(self, '_debug_saved'):
                try:
                    page_html = browser_page.content()
                    with open("debug_page_html.html", "w", encoding="utf-8") as f:
                        f.write(page_html)
                    logger.info("调试：页面 HTML 已保存到 debug_page_html.html")
                    self._debug_saved = True
                except Exception as debug_e:
                    logger.debug(f"保存调试 HTML 失败: {debug_e}")

            comments = []

            # 尝试多种评论选择器
            comment_selectors = [
                ".comment-main-list-item-content-comment span",  # 什么值得买正确的选择器
                "#commentTabBlockNew .comment_conBox .comment_conWrap p",  # 旧版评论
                ".comment-list .comment-item .comment-content",  # 新版评论
                ".comment_listBox .comment-con",  # 另一种格式
                ".comment-list p.comment-con",  # 简化选择器
                ".comment_conWrap p",  # 评论内容
                ".comment-con",  # 简化
                ".comment-item .comment-text",  # 评论文本
                ".comment-card p",  # 评论卡片
                "[data-comment]",  # 带评论属性的元素
            ]

            logger.debug(f"尝试 {len(comment_selectors)} 种评论选择器")

            for selector in comment_selectors:
                try:
                    elements = browser_page.locator(selector).all()
                    if elements:
                        for elem in elements[:self.MAX_COMMENTS]:
                            text = elem.text_content().strip()
                            if text and len(text) > 5:  # 过滤太短的评论
                                comments.append(text)
                        if comments:
                            logger.info(f"使用选择器 {selector} 获取到 {len(comments)} 条评论")
                            break
                except Exception as e:
                    logger.debug(f"选择器 {selector} 失败: {e}")
                    continue

            # 如果上面没找到，尝试获取热门评论
            if not comments:
                try:
                    hot_elements = browser_page.locator(".hot-comment .comment-content, .hotCommentList p").all()
                    for elem in hot_elements[:self.MAX_COMMENTS]:
                        text = elem.text_content().strip()
                        if text and len(text) > 5:
                            comments.append(text)
                except Exception:
                    pass

            if comments:
                logger.info(f"共获取 {len(comments)} 条评论")
                return "\n".join(comments[:self.MAX_COMMENTS])
            else:
                logger.info("未找到评论")
                return ""

        except Exception as e:
            logger.error(f"抓取评论失败: {e}")
            return ""

    def search_crawl(self, keyword: str, max_pages: int = None, monitor_id: int = None) -> Dict:
        """
        执行定向搜索爬取

        Args:
            keyword: 搜索关键词
            max_pages: 最大页数
            monitor_id: 监控ID（可选）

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
        search_log_id = None

        try:
            db = SessionLocal()
            crud = ProductCRUD(db)
            monitor_crud = MonitorCRUD(db)
            log_crud = SearchLogCRUD(db)

            # 创建搜索日志
            search_log = log_crud.create_search_log(keyword=keyword, monitor_id=monitor_id)
            search_log_id = search_log.id

            existing_ids = crud.get_existing_article_ids()
            log_msg = f"开始定向搜索: {keyword}，数据库已有 {len(existing_ids)} 条记录，最大页数: {max_pages}"
            logger.info(log_msg)
            log_crud.append_log(search_log_id, log_msg)

            all_products: List[ProductCreate] = []  # 所有搜索结果（用于监控匹配）
            new_products: List[ProductCreate] = []  # 新商品（用于保存）

            for page in range(1, max_pages + 1):
                page_msg = f"正在搜索第 {page}/{max_pages} 页..."
                logger.info(f"搜索 '{keyword}' {page_msg}")
                log_crud.append_log(search_log_id, page_msg)

                items = self._fetch_search_page(keyword, page)
                page_result_msg = f"第 {page} 页获取到 {len(items)} 条结果"
                logger.info(page_result_msg)
                log_crud.append_log(search_log_id, page_result_msg)

                if not items:
                    log_crud.append_log(search_log_id, "本页无结果，停止搜索")
                    break

                for item in items:
                    article_id = str(item.get('article_id', ''))
                    if not article_id:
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

                    # 所有商品都用于监控匹配
                    all_products.append(product)

                    # 只有新商品才保存
                    if article_id not in existing_ids:
                        new_products.append(product)
                        existing_ids.add(article_id)

                # 页间延时
                sleep_time = random.uniform(1.5, 3.0)
                time.sleep(sleep_time)

            # 保存新商品
            save_msg = f"开始保存 {len(new_products)} 条新商品到数据库..."
            logger.info(save_msg)
            log_crud.append_log(search_log_id, save_msg)

            for product in new_products:
                crud.create(product)
                new_count += 1

            db.commit()
            save_done_msg = f"保存完成，新增 {new_count} 条商品，共 {len(all_products)} 条结果待匹配"
            logger.info(save_done_msg)
            log_crud.append_log(search_log_id, save_done_msg)

            # 检查监控匹配并调用 AI 分析（对所有搜索结果）
            if all_products:
                match_msg = "开始检查监控匹配..."
                logger.info(match_msg)
                log_crud.append_log(search_log_id, match_msg)

                alert_count = self._check_and_analyze(db, all_products, monitor_crud, search_log_id, log_crud)

                match_done_msg = f"匹配完成，创建 {alert_count} 条告警"
                logger.info(match_done_msg)
                log_crud.append_log(search_log_id, match_done_msg)

            # 更新搜索日志为成功状态
            log_crud.update_search_log(
                log_id=search_log_id,
                status="success",
                products_found=len(all_products),
                alerts_created=alert_count
            )

            return {
                "success": True,
                "message": f"搜索完成，新增 {new_count} 条商品，{alert_count} 条命中",
                "new_count": new_count,
                "alert_count": alert_count
            }

        except Exception as e:
            error_msg = f"定向搜索异常: {e}"
            logger.error(error_msg, exc_info=True)

            # 检测是否是浏览器连接问题
            error_str = str(e).lower()
            is_browser_error = any(kw in error_str for kw in [
                'connection', 'refused', 'reset', 'broken',
                'target computer', 'playwright', 'browser'
            ])

            if search_log_id:
                try:
                    detailed_error = str(e)
                    if is_browser_error:
                        detailed_error = f"浏览器连接错误: {e}\n提示：这可能是由于访问过于频繁触发反爬限制，系统会自动重试。"

                    log_crud.append_log(search_log_id, f"❌ 搜索失败: {detailed_error}")
                    log_crud.update_search_log(
                        log_id=search_log_id,
                        status="failed",
                        error_message=detailed_error
                    )
                except:
                    pass

            return {"success": False, "message": str(e), "new_count": 0, "alert_count": 0}
        finally:
            TargetedSpider._is_running = False
            if 'db' in locals():
                db.close()

    def _check_and_analyze(self, db, products: List[ProductCreate], monitor_crud: MonitorCRUD,
                          search_log_id: int = None, log_crud: SearchLogCRUD = None) -> int:
        """
        检查商品是否匹配监控条件，并进行 AI 分析

        新流程：
        1. 收集所有匹配的商品
        2. 按SKU进行AI聚合
        3. 每个聚合组收集评论
        4. 找出最低价
        5. 用完整信息做一次AI分析
        """
        monitors = monitor_crud.get_monitors(enabled_only=True)

        if not monitors:
            return 0

        # 获取已存在的告警（避免重复）
        existing_alerts = set()
        try:
            from app.models.monitor import MonitorAlert
            alerts = db.query(MonitorAlert.monitor_id, MonitorAlert.product_id).all()
            existing_alerts = {(a.monitor_id, a.product_id) for a in alerts}
        except Exception as e:
            logger.warning(f"获取已有告警失败: {e}")

        # 第一步：收集所有匹配的商品，按 monitor_id 分组
        matched_by_monitor: Dict[int, List[Dict]] = {}

        for product in products:
            matched = monitor_crud.check_product_match(
                title=product.title,
                price_str=product.price,
                monitors=monitors,
                log_crud=log_crud,
                search_log_id=search_log_id
            )

            for monitor in matched:
                # 检查是否已存在告警
                if (monitor.id, product.article_id) in existing_alerts:
                    logger.debug(f"跳过已存在的告警: [{monitor.keyword}] {product.article_id}")
                    continue

                if monitor.id not in matched_by_monitor:
                    matched_by_monitor[monitor.id] = []

                # 解析价格数值
                price_value = monitor_crud._parse_price(product.price)

                matched_by_monitor[monitor.id].append({
                    'product': product,
                    'monitor': monitor,
                    'price_value': price_value
                })

        if not matched_by_monitor:
            return 0

        # 第二步：对每个 monitor 的商品进行 SKU 聚合
        alert_count = 0

        for monitor_id, items in matched_by_monitor.items():
            monitor = items[0]['monitor']
            msg = f"处理监控 [{monitor.keyword}] 的 {len(items)} 个匹配商品..."
            logger.info(msg)
            if log_crud and search_log_id:
                log_crud.append_log(search_log_id, msg)

            # 用 AI 对商品按 SKU 聚合
            sku_groups = self._ai_group_products([item['product'].title for item in items])

            # 第三步：对每个 SKU 组进行处理
            for sku_name, indices in sku_groups.items():
                group_items = [items[i] for i in indices if i < len(items)]
                if not group_items:
                    continue

                msg = f"处理聚合组 [{sku_name}]，包含 {len(group_items)} 个商品"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

                # 收集该组所有商品的评论
                all_comments = self._collect_group_comments(group_items)

                # 找出最低价
                min_item = min(group_items, key=lambda x: x['price_value'] if x['price_value'] else float('inf'))

                msg = f"最低价: {min_item['product'].price} ({min_item['product'].mall})"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

                # 用聚合信息做 AI 分析
                analyzer = get_analyzer()
                # 获取用户偏好
                user_preferences = getattr(monitor, 'preferences', None) or ''
                extra_info = self._build_group_extra_info(group_items, all_comments, user_preferences)

                msg = f"开始 AI 分析 (收集到 {len(all_comments)} 条评论)..."
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

                ai_result = analyzer.analyze(
                    title=sku_name,
                    price=min_item['product'].price,
                    mall=min_item['product'].mall,
                    extra_info=extra_info
                )
                ai_analysis = ai_result.get("analysis", "") if ai_result else ""

                msg = f"AI 分析完成: {ai_analysis[:100] if ai_analysis else '无'}..."
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

                # 第四步：创建聚合组和 alerts
                group_id = monitor_crud.create_alert_group_batch(
                    monitor_id=monitor_id,
                    sku_name=sku_name,
                    min_price=min_item['price_value'],
                    min_price_url=min_item['product'].url,
                    min_price_mall=min_item['product'].mall,
                    link_count=len(group_items),
                    ai_analysis=ai_analysis
                )

                # 创建每个商品的 alert
                for item in group_items:
                    product = item['product']
                    monitor_crud.create_alert_simple(
                        monitor_id=monitor_id,
                        group_id=group_id,
                        product_id=product.article_id,
                        title=product.title,
                        price=product.price,
                        price_value=item['price_value'],
                        url=product.url,
                        mall=product.mall
                    )
                    existing_alerts.add((monitor_id, product.article_id))
                    alert_count += 1

                msg = f"✅ 聚合组 [{sku_name}] 已创建，包含 {len(group_items)} 个链接，最低价 {min_item['product'].price}"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)
                if ai_analysis:
                    msg = f"AI 分析: {ai_analysis[:80]}..."
                    logger.info(msg)
                    if log_crud and search_log_id:
                        log_crud.append_log(search_log_id, msg)

        if alert_count > 0:
            msg = f"📊 本次定向搜索共 {alert_count} 条监控命中"
            logger.info(msg)
            if log_crud and search_log_id:
                log_crud.append_log(search_log_id, msg)

        return alert_count

    def _ai_group_products(self, titles: List[str]) -> Dict[str, List[int]]:
        """
        使用 AI 对商品按 SKU 聚合

        Args:
            titles: 商品标题列表

        Returns:
            { sku_name: [商品索引列表] }
        """
        if not titles:
            return {}

        # 如果只有一个商品，直接返回
        if len(titles) == 1:
            sku_name = self._ai_extract_sku(titles[0])
            return {sku_name: [0]}

        try:
            analyzer = get_analyzer()
            settings = get_settings()

            if not analyzer.client:
                # 没有 AI，每个商品单独成组
                return {title[:50]: [i] for i, title in enumerate(titles)}

            # 构建标题列表
            title_list = "\n".join([f"{i+1}. {t}" for i, t in enumerate(titles)])

            prompt = f"""将以下商品按 SKU（同一款产品）进行分组。

商品列表:
{title_list}

规则：
- 同一款产品的不同渠道/价格/促销应归为同一组
- 不同配置（如内存大小、颜色）视为同一组
- 不同型号（如 Pad5 vs Pad5 Pro）是不同组

输出格式（每行一个分组）：
SKU名称|商品编号（逗号分隔）

例如：
小米Pad 6|1,3,5
华为MatePad 11|2,4

只输出分组结果，不要解释。"""

            response = analyzer.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0
            )

            result = response.choices[0].message.content.strip()
            logger.info(f"AI SKU 聚合结果:\n{result}")

            # 解析结果
            groups = {}
            for line in result.split("\n"):
                line = line.strip()
                if not line or "|" not in line:
                    continue
                parts = line.split("|")
                if len(parts) != 2:
                    continue
                sku_name = parts[0].strip()
                try:
                    indices = [int(x.strip()) - 1 for x in parts[1].split(",") if x.strip().isdigit()]
                    if indices:
                        groups[sku_name] = indices
                except Exception:
                    continue

            # 检查是否有遗漏的商品
            all_indices = set()
            for indices in groups.values():
                all_indices.update(indices)

            for i in range(len(titles)):
                if i not in all_indices:
                    # 遗漏的商品单独成组
                    sku_name = self._ai_extract_sku(titles[i])
                    groups[sku_name] = [i]

            return groups

        except Exception as e:
            logger.warning(f"AI SKU 聚合失败: {e}")
            # 降级：每个商品单独成组
            return {title[:50]: [i] for i, title in enumerate(titles)}

    def _ai_extract_sku(self, title: str) -> str:
        """使用 AI 提取 SKU 名称"""
        try:
            analyzer = get_analyzer()
            settings = get_settings()

            if not analyzer.client:
                return title[:100]

            prompt = f"""从商品标题中提取标准化的 SKU 名称（品牌+型号+关键规格）。

商品标题: {title}

要求：
1. 保留品牌、型号、核心规格（如尺寸、内存、颜色等）
2. 去掉促销信息、店铺名称、冗余描述
3. 简洁明了，一般 20 字以内

只输出 SKU 名称，不要解释。"""

            response = analyzer.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=50,
                temperature=0
            )

            sku = response.choices[0].message.content.strip()
            logger.info(f"AI提取SKU: {title[:30]}... -> {sku}")
            return sku[:200]

        except Exception as e:
            logger.warning(f"AI提取SKU失败: {e}")
            return title[:100]

    def _collect_group_comments(self, group_items: List[Dict]) -> List[str]:
        """
        收集聚合组的所有商品评论（增强反检测版本）

        Args:
            group_items: 组内商品列表

        Returns:
            评论列表，每个元素包含商品标题和评论
        """
        all_comments = []

        # 按评论数排序，优先抓取有评论的商品
        sorted_items = sorted(
            group_items,
            key=lambda x: x['product'].comments if hasattr(x['product'], 'comments') else 0,
            reverse=True
        )

        # 最多抓取 5 个商品的评论
        fetched_count = 0
        consecutive_failures = 0  # 连续失败计数
        max_consecutive_failures = 3  # 最大连续失败次数

        for item in sorted_items:
            if fetched_count >= 5:
                break

            # 如果连续失败太多，停止抓取评论
            if consecutive_failures >= max_consecutive_failures:
                logger.warning(f"连续失败 {consecutive_failures} 次，停止评论抓取")
                break

            product = item['product']
            if not product.url:
                continue

            try:
                logger.info(f"抓取评论: {product.title[:30]}... (评论数: {getattr(product, 'comments', 0)})")
                comments = self._fetch_comments(product.url)

                # 检测是否因为验证码而失败
                if not comments:
                    logger.info(f"未找到评论或遇到验证码")
                    consecutive_failures += 1
                else:
                    all_comments.append(f"【{product.title[:40]}...】\n{comments}")
                    logger.info(f"成功获取评论: {len(comments)} 字符")
                    fetched_count += 1
                    consecutive_failures = 0  # 重置失败计数

            except Exception as e:
                logger.warning(f"获取评论失败: {e}")
                consecutive_failures += 1

            # 评论抓取间隔（降低频率避免触发反爬：60秒）
            time.sleep(random.uniform(50.0, 70.0))  # 50-70秒随机间隔

        return all_comments

    def _build_group_extra_info(self, group_items: List[Dict], comments: List[str], user_preferences: str = "") -> str:
        """
        构建聚合组的额外信息（用于 AI 分析）

        Args:
            group_items: 组内商品列表
            comments: 评论列表
            user_preferences: 用户偏好

        Returns:
            额外信息字符串
        """
        parts = []

        # 添加用户偏好（最重要，放最前面）
        if user_preferences:
            parts.append(f"【用户偏好】{user_preferences}")
            parts.append("请根据用户偏好来评估商品是否符合需求，并在评分中体现。\n")

        # 添加链接数量和价格区间信息
        prices = [item['price_value'] for item in group_items if item['price_value']]
        if prices:
            min_price = min(prices)
            max_price = max(prices)
            if min_price == max_price:
                parts.append(f"共有 {len(group_items)} 个链接，统一价格 {min_price} 元")
            else:
                parts.append(f"共有 {len(group_items)} 个链接，价格区间 {min_price} - {max_price} 元")

        # 添加商城信息
        malls = list(set(item['product'].mall for item in group_items if item['product'].mall))
        if malls:
            parts.append(f"来源商城: {', '.join(malls[:5])}")

        # 添加价格排行（前5个最低价）
        sorted_items = sorted(group_items, key=lambda x: x['price_value'] if x['price_value'] else float('inf'))
        if len(sorted_items) > 1:
            parts.append("\n【价格排行（从低到高）】")
            for i, item in enumerate(sorted_items[:5]):
                product = item['product']
                parts.append(f"{i+1}. {product.price} - {product.title[:40]}...")

        # 添加评论
        if comments:
            parts.append("\n【网友评论】")
            parts.extend(comments)
        else:
            parts.append("\n【网友评论】暂未获取到评论")

        return "\n".join(parts)


# 单例
_targeted_spider: Optional[TargetedSpider] = None


def get_targeted_spider() -> TargetedSpider:
    global _targeted_spider
    if _targeted_spider is None:
        _targeted_spider = TargetedSpider()
    return _targeted_spider
