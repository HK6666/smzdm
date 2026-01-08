"""
Cookie 管理模块
支持从文件加载浏览器 cookies
"""
import json
import logging
from typing import List, Dict
from playwright.sync_api import BrowserContext

logger = logging.getLogger(__name__)


def load_cookies_from_file(cookie_file: str = "smzdm_cookies.json") -> List[Dict]:
    """
    从 JSON 文件加载 cookies

    Args:
        cookie_file: cookie 文件路径

    Returns:
        cookies 列表
    """
    try:
        with open(cookie_file, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
        logger.info(f"成功加载 {len(cookies)} 条 cookies")
        return cookies
    except FileNotFoundError:
        logger.warning(f"Cookie 文件不存在: {cookie_file}")
        return []
    except Exception as e:
        logger.error(f"加载 cookies 失败: {e}")
        return []


def add_cookies_to_context(context: BrowserContext, cookies: List[Dict]) -> bool:
    """
    将 cookies 添加到浏览器上下文

    Args:
        context: Playwright BrowserContext
        cookies: cookies 列表

    Returns:
        是否成功
    """
    try:
        # 清理和验证 cookies 格式
        cleaned_cookies = []
        for cookie in cookies:
            cleaned_cookie = cookie.copy()

            # 修正 sameSite 值（Playwright 要求严格的枚举值）
            if 'sameSite' in cleaned_cookie:
                sameSite = str(cleaned_cookie['sameSite']).lower()
                if sameSite not in ['strict', 'lax', 'none']:
                    # 默认使用 'lax'
                    cleaned_cookie['sameSite'] = 'Lax'
                else:
                    # 统一大写
                    cleaned_cookie['sameSite'] = sameSite.capitalize()

            # 确保必需字段存在
            if 'name' not in cleaned_cookie or 'value' not in cleaned_cookie:
                continue

            cleaned_cookies.append(cleaned_cookie)

        context.add_cookies(cleaned_cookies)
        logger.info(f"成功添加 {len(cleaned_cookies)} 条 cookies 到浏览器")
        return True
    except Exception as e:
        logger.error(f"添加 cookies 失败: {e}")
        return False


# 示例 cookies 格式
EXAMPLE_COOKIES = [
    {
        "name": "key_name",
        "value": "key_value",
        "domain": ".smzdm.com",
        "path": "/",
        "expires": 1735689600,
        "httpOnly": True,
        "secure": True,
        "sameSite": "Lax"
    }
]


def create_example_cookie_file():
    """创建示例 cookie 文件"""
    with open("smzdm_cookies.example.json", 'w', encoding='utf-8') as f:
        json.dump(EXAMPLE_COOKIES, f, indent=2, ensure_ascii=False)
    logger.info("已创建示例 cookie 文件: smzdm_cookies.example.json")


if __name__ == "__main__":
    create_example_cookie_file()
    print("\n" + "=" * 60)
    print("如何获取 Cookies：")
    print("=" * 60)
    print("""
1. 在 Chrome 浏览器访问 https://www.smzdm.com 并登录
2. 按 F12 打开开发者工具
3. 切换到 Application 标签页
4. 左侧菜单 > Cookies > https://www.smzdm.com
5. 手动复制所有 cookies，或使用 EditThisCookie 扩展导出

推荐使用 EditThisCookie 扩展：
1. 安装 EditThisCookie 扩展
2. 访问 smzdm.com 并登录
3. 点击扩展图标 > Export > 下载 JSON 文件
4. 将导出的文件重命名为 smzdm_cookies.json

保存位置：将 smzdm_cookies.json 放在项目根目录
    """)
