"""商品 CRUD 操作"""
from typing import List, Optional, Set
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, func
from app.models.product import Product
from app.schemas.product import ProductCreate


class ProductCRUD:
    def __init__(self, db: Session):
        self.db = db

    def create(self, product: ProductCreate) -> Product:
        """创建商品记录"""
        db_product = Product(**product.model_dump())
        self.db.add(db_product)
        self.db.flush()
        return db_product

    def get_by_article_id(self, article_id: str) -> Optional[Product]:
        """根据 article_id 获取商品"""
        return self.db.query(Product).filter(Product.article_id == article_id).first()

    def get_existing_article_ids(self) -> Set[str]:
        """获取所有已存在的 article_id 集合（用于去重）"""
        results = self.db.query(Product.article_id).all()
        return {r[0] for r in results}

    def get_list(
        self,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        keyword: Optional[str] = None,
        min_voted: Optional[int] = None,
        min_comments: Optional[int] = None,
        sort_by: str = "article_time",
        sort_order: str = "desc"
    ) -> tuple[List[Product], int]:
        """分页获取商品列表"""
        query = self.db.query(Product)

        # 分类筛选（模糊匹配）
        if category:
            query = query.filter(Product.category.contains(category))

        # 关键词搜索
        if keyword:
            query = query.filter(Product.title.contains(keyword))

        # 点值过滤
        if min_voted is not None:
            query = query.filter(Product.voted >= min_voted)

        # 评论数过滤
        if min_comments is not None:
            query = query.filter(Product.comments >= min_comments)

        # 获取总数
        total = query.count()

        # 排序
        sort_column = getattr(Product, sort_by, Product.article_time)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # 分页
        offset = (page - 1) * page_size
        products = query.offset(offset).limit(page_size).all()

        return products, total

    def get_stats(self) -> dict:
        """获取统计信息"""
        total = self.db.query(func.count(Product.id)).scalar()

        # 今日新增
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_count = self.db.query(func.count(Product.id)).filter(
            Product.created_at >= today
        ).scalar()

        # 最后更新时间
        last_product = self.db.query(Product).order_by(desc(Product.created_at)).first()
        last_update = last_product.created_at if last_product else None

        return {
            "total_products": total or 0,
            "today_products": today_count or 0,
            "last_update": last_update
        }

    def bulk_create(self, products: List[ProductCreate]) -> int:
        """批量创建商品"""
        count = 0
        for product in products:
            if not self.get_by_article_id(product.article_id):
                self.create(product)
                count += 1
        self.db.commit()
        return count

    def get_recent_products(self, hours: int = 24) -> List[Product]:
        """获取最近N小时内的商品"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return self.db.query(Product).filter(
            Product.created_at >= cutoff_time
        ).all()

    def delete_by_article_id(self, article_id: str) -> bool:
        """根据 article_id 删除商品"""
        product = self.get_by_article_id(article_id)
        if product:
            self.db.delete(product)
            self.db.commit()
            return True
        return False

    def delete_by_article_ids(self, article_ids: List[str]) -> int:
        """批量删除商品"""
        count = self.db.query(Product).filter(
            Product.article_id.in_(article_ids)
        ).delete(synchronize_session=False)
        self.db.commit()
        return count

    def delete_old_products(self, hours: int = 24) -> int:
        """删除超过N小时的旧数据"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        count = self.db.query(Product).filter(
            Product.created_at < cutoff_time
        ).delete(synchronize_session=False)
        self.db.commit()
        return count
