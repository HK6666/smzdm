"""监控 API 路由"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database.connection import get_db
from app.crud.monitor import MonitorCRUD

router = APIRouter(prefix="/api/monitor", tags=["monitor"])


@router.get("/list")
async def get_monitors(db: Session = Depends(get_db)):
    """获取监控列表"""
    crud = MonitorCRUD(db)
    monitors = crud.get_monitors(enabled_only=False)
    return {
        "items": [
            {
                "id": m.id,
                "keyword": m.keyword,
                "max_price": m.max_price,
                "enabled": m.enabled,
                "created_at": m.created_at
            }
            for m in monitors
        ]
    }


@router.post("/add")
async def add_monitor(
    keyword: str = Query(..., min_length=1, description="监控关键词"),
    max_price: Optional[float] = Query(None, ge=0, description="最高价格"),
    db: Session = Depends(get_db)
):
    """添加监控"""
    crud = MonitorCRUD(db)
    monitor = crud.create_monitor(keyword=keyword, max_price=max_price)
    return {
        "success": True,
        "message": f"已添加监控: {keyword}",
        "data": {
            "id": monitor.id,
            "keyword": monitor.keyword,
            "max_price": monitor.max_price
        }
    }


@router.post("/delete/{monitor_id}")
async def delete_monitor(monitor_id: int, db: Session = Depends(get_db)):
    """删除监控"""
    crud = MonitorCRUD(db)
    if crud.delete_monitor(monitor_id):
        return {"success": True, "message": "监控已删除"}
    raise HTTPException(status_code=404, detail="监控不存在")


@router.post("/toggle/{monitor_id}")
async def toggle_monitor(monitor_id: int, db: Session = Depends(get_db)):
    """切换监控启用状态"""
    crud = MonitorCRUD(db)
    monitor = crud.toggle_monitor(monitor_id)
    if monitor:
        status = "启用" if monitor.enabled else "禁用"
        return {"success": True, "message": f"监控已{status}", "enabled": monitor.enabled}
    raise HTTPException(status_code=404, detail="监控不存在")


@router.get("/alerts")
async def get_alerts(
    unread_only: bool = Query(False, description="只看未读"),
    db: Session = Depends(get_db)
):
    """获取提醒列表"""
    crud = MonitorCRUD(db)
    alerts = crud.get_alerts(unread_only=unread_only)
    unread_count = crud.get_unread_count()
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": a.id,
                "monitor_id": a.monitor_id,
                "product_id": a.product_id,
                "title": a.title,
                "price": a.price,
                "url": a.url,
                "mall": a.mall,
                "ai_analysis": a.ai_analysis,
                "is_read": a.is_read,
                "created_at": a.created_at
            }
            for a in alerts
        ]
    }


@router.post("/alerts/read/{alert_id}")
async def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    """标记提醒为已读"""
    crud = MonitorCRUD(db)
    if crud.mark_as_read(alert_id):
        return {"success": True}
    raise HTTPException(status_code=404, detail="提醒不存在")


@router.post("/alerts/read-all")
async def mark_all_alerts_read(db: Session = Depends(get_db)):
    """全部标记为已读"""
    crud = MonitorCRUD(db)
    count = crud.mark_all_as_read()
    return {"success": True, "count": count}
