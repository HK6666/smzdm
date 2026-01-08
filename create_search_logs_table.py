"""
创建 search_logs 表
"""
from app.database.connection import engine, Base
from app.models.monitor import SearchLog

def create_table():
    print("创建 search_logs 表...")
    SearchLog.__table__.create(engine, checkfirst=True)
    print("✓ 表创建成功")

if __name__ == "__main__":
    create_table()
