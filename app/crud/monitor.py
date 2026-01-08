"""监控 CRUD 操作"""
import re
import logging
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.monitor import Monitor, MonitorAlert, AlertGroup

logger = logging.getLogger(__name__)


class MonitorCRUD:
    def __init__(self, db: Session):
        self.db = db

    def create_monitor(self, keyword: str, max_price: Optional[float] = None, preferences: Optional[str] = None) -> Monitor:
        """创建监控"""
        # 如果有偏好，先用AI整理成结构化格式
        if preferences:
            preferences = self._ai_parse_preferences(keyword, preferences)

        monitor = Monitor(keyword=keyword, max_price=max_price, preferences=preferences)
        self.db.add(monitor)
        self.db.commit()
        self.db.refresh(monitor)
        return monitor

    def _ai_parse_preferences(self, keyword: str, raw_preferences: str) -> str:
        """使用AI将用户偏好整理成结构化格式"""
        try:
            from app.services.ai_analyzer import get_analyzer
            from app.config import get_settings

            analyzer = get_analyzer()
            settings = get_settings()

            if not analyzer.client:
                return raw_preferences

            prompt = f"""将用户的购买偏好整理成结构化的评估标准。

商品类型: {keyword}
用户输入: {raw_preferences}

请整理成以下格式（只保留用户提到的维度）：
- 【维度名】: 具体要求

示例输出：
- 【内存】: 8GB以上优先
- 【品牌】: 偏好国产（小米、华为、vivo）
- 【价格】: 性价比优先，2000以内最佳
- 【屏幕】: 高刷新率，不要曲面屏

注意：
1. 只输出结构化的偏好，不要解释
2. 根据商品类型补充合理的具体参数
3. 如果用户没提到某个维度，不要添加"""

            response = analyzer.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.3
            )

            result = response.choices[0].message.content.strip()
            logger.info(f"AI整理偏好: {raw_preferences} -> {result[:50]}...")
            return result

        except Exception as e:
            logger.warning(f"AI整理偏好失败: {e}")
            return raw_preferences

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
        """创建提醒记录（带 AI 聚合）"""
        price_value = self._parse_price(price)

        # 查找或创建聚合组
        group = self._find_or_create_group(monitor_id, title, price_value, url, mall, ai_analysis)

        alert = MonitorAlert(
            monitor_id=monitor_id,
            group_id=group.id if group else None,
            product_id=product_id,
            title=title,
            price=price,
            price_value=price_value,
            url=url,
            mall=mall,
            ai_analysis=ai_analysis
        )
        self.db.add(alert)
        self.db.commit()

        # 更新聚合组的最低价
        if group and price_value:
            self._update_group_min_price(group)

        return alert

    def _find_or_create_group(self, monitor_id: int, title: str, price_value: float, url: str, mall: str, ai_analysis: str) -> Optional[AlertGroup]:
        """查找匹配的聚合组，如果没有则创建新组"""
        # 获取该监控下的所有聚合组
        existing_groups = self.db.query(AlertGroup).filter(
            AlertGroup.monitor_id == monitor_id
        ).all()

        # 如果有现有分组，用 AI 判断是否属于某个分组
        if existing_groups:
            matched_group = self._ai_find_group(title, existing_groups)
            if matched_group:
                # 更新链接数量
                matched_group.link_count += 1
                return matched_group

        # 没有匹配的分组，创建新分组
        sku_name = self._ai_extract_sku(title)
        group = AlertGroup(
            monitor_id=monitor_id,
            sku_name=sku_name,
            min_price=price_value,
            min_price_url=url,
            min_price_mall=mall,
            link_count=1,
            ai_analysis=ai_analysis
        )
        self.db.add(group)
        self.db.flush()  # 获取 ID
        return group

    def _ai_extract_sku(self, title: str) -> str:
        """使用 AI 提取 SKU 名称"""
        try:
            from app.services.ai_analyzer import get_analyzer
            from app.config import get_settings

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

    def _ai_find_group(self, title: str, groups: List[AlertGroup]) -> Optional[AlertGroup]:
        """使用 AI 判断商品属于哪个聚合组"""
        try:
            from app.services.ai_analyzer import get_analyzer
            from app.config import get_settings

            analyzer = get_analyzer()
            settings = get_settings()

            if not analyzer.client:
                return None

            # 构建分组列表
            group_list = "\n".join([f"{i+1}. {g.sku_name}" for i, g in enumerate(groups)])

            prompt = f"""判断商品属于哪个分组（同一个 SKU/产品）。

商品标题: {title}

现有分组:
{group_list}

规则：
- 同一款产品的不同渠道/价格/促销应归为同一组
- 不同配置（如内存大小、颜色）视为同一组
- 不同型号（如 Pad5 vs Pad5 Pro）是不同组

回答格式：只输出数字（1-{len(groups)}），如果都不匹配输出 0"""

            response = analyzer.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10,
                temperature=0
            )

            result = response.choices[0].message.content.strip()
            # 提取数字
            match = re.search(r'\d+', result)
            if match:
                idx = int(match.group()) - 1
                if 0 <= idx < len(groups):
                    logger.info(f"AI聚合: {title[:30]}... -> 分组[{groups[idx].sku_name}]")
                    return groups[idx]

            logger.info(f"AI聚合: {title[:30]}... -> 新分组")
            return None

        except Exception as e:
            logger.warning(f"AI聚合失败: {e}")
            return None

    def _update_group_min_price(self, group: AlertGroup):
        """更新聚合组的最低价"""
        # 查询该组所有告警的最低价
        alerts = self.db.query(MonitorAlert).filter(
            MonitorAlert.group_id == group.id,
            MonitorAlert.price_value.isnot(None)
        ).order_by(MonitorAlert.price_value).all()

        if alerts:
            min_alert = alerts[0]
            group.min_price = min_alert.price_value
            group.min_price_url = min_alert.url
            group.min_price_mall = min_alert.mall

    def get_alert_groups(self, unread_only: bool = False, limit: int = 50) -> List[Dict]:
        """获取聚合后的告警列表"""
        query = self.db.query(AlertGroup)
        if unread_only:
            query = query.filter(AlertGroup.is_read == False)
        groups = query.order_by(desc(AlertGroup.updated_at)).limit(limit).all()

        result = []
        for group in groups:
            # 获取该组下的所有告警
            alerts = self.db.query(MonitorAlert).filter(
                MonitorAlert.group_id == group.id
            ).order_by(MonitorAlert.price_value).all()

            result.append({
                "id": group.id,
                "monitor_id": group.monitor_id,
                "sku_name": group.sku_name,
                "min_price": group.min_price,
                "min_price_url": group.min_price_url,
                "min_price_mall": group.min_price_mall,
                "link_count": group.link_count,
                "ai_analysis": group.ai_analysis,
                "is_read": group.is_read,
                "created_at": group.created_at,
                "updated_at": group.updated_at,
                "alerts": [{
                    "id": a.id,
                    "title": a.title,
                    "price": a.price,
                    "price_value": a.price_value,
                    "url": a.url,
                    "mall": a.mall,
                    "created_at": a.created_at
                } for a in alerts]
            })

        return result

    def get_unread_group_count(self) -> int:
        """获取未读聚合组数量"""
        return self.db.query(AlertGroup).filter(AlertGroup.is_read == False).count()

    def mark_group_as_read(self, group_id: int) -> bool:
        """标记聚合组为已读"""
        group = self.db.query(AlertGroup).filter(AlertGroup.id == group_id).first()
        if group:
            group.is_read = True
            self.db.commit()
            return True
        return False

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

    def clear_all_alerts(self) -> int:
        """清空所有告警和聚合组"""
        # 先删除告警
        alert_count = self.db.query(MonitorAlert).delete()
        # 再删除聚合组
        group_count = self.db.query(AlertGroup).delete()
        self.db.commit()
        return alert_count + group_count

    def create_alert_group_batch(
        self,
        monitor_id: int,
        sku_name: str,
        min_price: Optional[float],
        min_price_url: str,
        min_price_mall: str,
        link_count: int,
        ai_analysis: str = ""
    ) -> int:
        """
        直接创建聚合组（外部已完成聚合和分析逻辑）

        Returns:
            聚合组 ID
        """
        group = AlertGroup(
            monitor_id=monitor_id,
            sku_name=sku_name,
            min_price=min_price,
            min_price_url=min_price_url,
            min_price_mall=min_price_mall,
            link_count=link_count,
            ai_analysis=ai_analysis
        )
        self.db.add(group)
        self.db.flush()  # 获取 ID
        self.db.commit()
        return group.id

    def create_alert_simple(
        self,
        monitor_id: int,
        group_id: int,
        product_id: str,
        title: str,
        price: str,
        price_value: Optional[float],
        url: str,
        mall: str = ""
    ) -> MonitorAlert:
        """
        简单创建告警记录（不做 AI 聚合，由外部处理）
        """
        alert = MonitorAlert(
            monitor_id=monitor_id,
            group_id=group_id,
            product_id=product_id,
            title=title,
            price=price,
            price_value=price_value,
            url=url,
            mall=mall,
            ai_analysis=""  # 分析在聚合组级别
        )
        self.db.add(alert)
        self.db.commit()
        return alert

    # 需要过滤的特殊活动关键词
    EXCLUDE_KEYWORDS = [
        "月黑风高", "神券", "几件", "件起", "件秒", "秒杀",
        "拼购", "团购", "预售", "定金", "尾款", "盲盒",
        "抽奖", "众筹", "白条", "分期免息",
        "加价购", "换购", "赠品", "试用", "体验",
        "积分兑", "金币", "红包", "补贴后",
    ]

    def check_product_match(self, title: str, price_str: str, monitors: List[Monitor], use_ai: bool = True,
                           log_crud=None, search_log_id: int = None) -> List[Monitor]:
        """检查商品是否匹配监控条件（AI智能匹配）"""
        matched = []

        # 解析价格
        price_value = self._parse_price(price_str)

        # 标准化标题用于匹配
        normalized_title = self._normalize_text(title.lower())

        # 检查是否包含特殊活动关键词，如果是则跳过
        combined_text = (title + " " + price_str).lower()
        for exclude_kw in self.EXCLUDE_KEYWORDS:
            if exclude_kw.lower() in combined_text:
                msg = f"过滤特殊活动: [{exclude_kw}] in [{title[:30]}...]"
                logger.debug(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)
                return []

        for monitor in monitors:
            msg = f"🔍 检查监控 [{monitor.keyword}] vs 商品 [{title[:40]}...]"
            logger.info(msg)
            if log_crud and search_log_id:
                log_crud.append_log(search_log_id, msg)

            # 标准化关键词
            normalized_keyword = self._normalize_text(monitor.keyword.lower())

            # 先用AI判断是否匹配（智能分词和语义理解）
            if use_ai:
                msg = "  → 调用AI智能匹配..."
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)
                keyword_matched = self._ai_match(monitor.keyword, title, log_crud, search_log_id)
            else:
                # AI不可用，回退到简单的字符串匹配
                keyword_matched = normalized_keyword in normalized_title
                msg = f"  → 规则匹配: {keyword_matched}"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

            if not keyword_matched:
                msg = "  ✗ AI判断: 不匹配"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)
                continue

            # 价格检查（如果设置了最高价）
            if monitor.max_price and price_value:
                if price_value > monitor.max_price:
                    msg = f"  ✗ 价格过滤: {price_value} > {monitor.max_price}"
                    logger.info(msg)
                    if log_crud and search_log_id:
                        log_crud.append_log(search_log_id, msg)
                    continue

            matched.append(monitor)
            msg = f"  ✅ 匹配成功: [{monitor.keyword}] ← {title[:40]}..."
            logger.info(msg)
            if log_crud and search_log_id:
                log_crud.append_log(search_log_id, msg)

        return matched

    def _ai_match(self, keyword: str, title: str, log_crud=None, search_log_id: int = None) -> bool:
        """使用 AI 判断商品标题是否匹配监控关键词"""
        try:
            from app.services.ai_analyzer import get_analyzer
            from app.config import get_settings

            analyzer = get_analyzer()
            settings = get_settings()

            if not analyzer.client:
                return False

            prompt = f"""判断商品是否是用户想要搜索的产品本身。

用户搜索关键词: {keyword}
商品标题: {title}

判断规则（重要）：
1. 首先对搜索关键词进行分词和理解
   - 例："vivo手机" = 品牌"vivo" + 产品类型"手机"
   - 例："小米笔记本" = 品牌"小米" + 产品类型"笔记本"
   - 例："华为手表" = 品牌"华为" + 产品类型"智能手表"

2. 匹配标准：
   ✓ 品牌和产品类型都匹配 → 返回 YES
   ✓ 同一产品的不同型号/配置 → 返回 YES
   ✗ 仅品牌不匹配类型（如手机vs耳机） → 返回 NO
   ✗ 配件、周边、耗材 → 返回 NO

3. 实际判断示例：
   - 搜索"vivo手机" vs "vivo X300 智能手机" → YES（品牌vivo + 类型手机）
   - 搜索"vivo手机" vs "vivo �牙耳机" → NO（品牌对但类型错）
   - 搜索"小米笔记本" vs "小米Air 13 笔记本电脑" → YES
   - 搜索"手机" vs "手机壳/充电宝" → NO（这是配件）

只回答 YES 或 NO（大写）。"""

            response = analyzer.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10,
                temperature=0
            )

            result = response.choices[0].message.content.strip().upper()
            is_match = result.startswith("YES")

            # 详细日志
            if is_match:
                msg = f"  ✓ AI判断: YES - [{keyword}] 匹配 [{title[:30]}...]"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)
            else:
                msg = f"  ✗ AI判断: NO - [{keyword}] 不匹配 [{title[:30]}...]"
                logger.info(msg)
                if log_crud and search_log_id:
                    log_crud.append_log(search_log_id, msg)

            return is_match

        except Exception as e:
            msg = f"AI匹配失败: {e}"
            logger.warning(msg)
            if log_crud and search_log_id:
                log_crud.append_log(search_log_id, msg)
            return False

    def _normalize_text(self, text: str) -> str:
        """
        标准化文本，处理同义词和变体
        - 英寸 -> 寸
        - 13.0寸 -> 13寸
        """
        # 英寸 -> 寸
        text = text.replace("英寸", "寸")
        # 处理 13.0寸 -> 13寸 (去掉 .0)
        text = re.sub(r'(\d+)\.0寸', r'\1寸', text)
        return text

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
