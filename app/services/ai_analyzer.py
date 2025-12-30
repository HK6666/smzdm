"""
AI 分析模块
调用 OpenAI API 分析商品是否值得购买
"""
import logging
from typing import Optional
from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


class AIAnalyzer:
    """AI 分析器"""

    SYSTEM_PROMPT = """你是一个专业的购物顾问，帮助用户判断商品是否值得购买。

分析时请考虑：
1. 价格是否合理（对比市场价）
2. 商品品牌和质量
3. 是否是刚需
4. 优惠力度如何
5. 潜在的坑（如阉割版、翻新机等）

请用简洁的中文回复，包含：
- 值得买指数：1-10分
- 简短理由（50字以内）
- 建议：买/观望/不买"""

    def __init__(self):
        self.client = None
        if settings.OPENAI_API_KEY:
            self.client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL
            )

    def analyze(self, title: str, price: str, mall: str = "", extra_info: str = "") -> Optional[dict]:
        """
        分析商品是否值得买

        Args:
            title: 商品标题
            price: 价格
            mall: 商城
            extra_info: 额外信息（评论、历史价格等）

        Returns:
            分析结果字典，包含 score, reason, suggestion
        """
        if not self.client:
            logger.warning("OpenAI API Key 未配置")
            return None

        try:
            user_content = f"""请分析这个商品是否值得购买：

商品：{title}
价格：{price}
商城：{mall or '未知'}
{f'其他信息：{extra_info}' if extra_info else ''}"""

            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": user_content}
                ],
                max_tokens=200,
                temperature=0.7
            )

            content = response.choices[0].message.content
            logger.info(f"AI 分析完成: {title[:20]}...")

            return {
                "analysis": content,
                "model": settings.OPENAI_MODEL,
                "success": True
            }

        except Exception as e:
            logger.error(f"AI 分析失败: {e}")
            return {
                "analysis": f"分析失败: {str(e)}",
                "model": settings.OPENAI_MODEL,
                "success": False
            }


# 单例
_analyzer: Optional[AIAnalyzer] = None


def get_analyzer() -> AIAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = AIAnalyzer()
    return _analyzer
