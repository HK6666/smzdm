"""
检查监控配置和匹配逻辑
"""
import sys
import codecs
if sys.platform == 'win32':
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

from app.database.connection import SessionLocal
from app.crud.monitor import MonitorCRUD
from app.crud.product import ProductCRUD

# 创建数据库会话
db = SessionLocal()

try:
    # 1. 查看所有监控
    monitor_crud = MonitorCRUD(db)
    monitors = monitor_crud.get_monitors(enabled_only=True)

    print("=" * 80)
    print("当前启用的监控列表:")
    print("=" * 80)
    for m in monitors:
        print(f"\n监控 ID: {m.id}")
        print(f"  关键词: '{m.keyword}'")
        print(f"  最高价格: {m.max_price}")
        print(f"  偏好: {m.preferences}")
        print(f"  启用状态: {m.enabled}")

    # 2. 查看最近的商品
    product_crud = ProductCRUD(db)
    products = product_crud.get_products(limit=50)

    print("\n" + "=" * 80)
    print("最近的商品（前50条）:")
    print("=" * 80)

    vivo_count = 0
    for p in products:
        title_lower = p.title.lower()
        if 'vivo' in title_lower:
            vivo_count += 1
            print(f"\n✓ 商品ID: {p.article_id}")
            print(f"  标题: {p.title}")
            print(f"  价格: {p.price}")
            print(f"  价格值: {p.price_value}")

    print(f"\n找到 {vivo_count} 个包含 'vivo' 的商品")

    # 3. 测试匹配逻辑
    print("\n" + "=" * 80)
    print("测试匹配逻辑:")
    print("=" * 80)

    for monitor in monitors:
        keyword = monitor.keyword.lower()
        print(f"\n监控关键词: '{keyword}'")
        for p in products:
            title_lower = p.title.lower()
            if keyword in title_lower:
                match = "✓ 匹配"
                # 检查价格
                if monitor.max_price and p.price_value:
                    if p.price_value > monitor.max_price:
                        match += f" 但价格({p.price_value}) > 限制({monitor.max_price})"
                print(f"  {match}: {p.title[:50]}...")

finally:
    db.close()
