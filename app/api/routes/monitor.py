"""监控 API 路由"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database.connection import get_db
from app.crud.monitor import MonitorCRUD
from app.crud.search_log import SearchLogCRUD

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
                "preferences": m.preferences,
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
    preferences: Optional[str] = Query(None, description="用户偏好（用于AI分析）"),
    db: Session = Depends(get_db)
):
    """添加监控"""
    crud = MonitorCRUD(db)
    monitor = crud.create_monitor(keyword=keyword, max_price=max_price, preferences=preferences)
    return {
        "success": True,
        "message": f"已添加监控: {keyword}",
        "data": {
            "id": monitor.id,
            "keyword": monitor.keyword,
            "max_price": monitor.max_price,
            "preferences": monitor.preferences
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
    grouped: bool = Query(True, description="是否聚合显示"),
    db: Session = Depends(get_db)
):
    """获取提醒列表（支持聚合显示）"""
    crud = MonitorCRUD(db)

    if grouped:
        # 返回聚合后的数据
        groups = crud.get_alert_groups(unread_only=unread_only)
        unread_count = crud.get_unread_group_count()
        return {
            "unread_count": unread_count,
            "grouped": True,
            "items": groups
        }
    else:
        # 返回原始告警列表
        alerts = crud.get_alerts(unread_only=unread_only)
        unread_count = crud.get_unread_count()
        return {
            "unread_count": unread_count,
            "grouped": False,
            "items": [
                {
                    "id": a.id,
                    "monitor_id": a.monitor_id,
                    "group_id": a.group_id,
                    "product_id": a.product_id,
                    "title": a.title,
                    "price": a.price,
                    "price_value": a.price_value,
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


@router.post("/alerts/group/read/{group_id}")
async def mark_group_read(group_id: int, db: Session = Depends(get_db)):
    """标记聚合组为已读"""
    crud = MonitorCRUD(db)
    if crud.mark_group_as_read(group_id):
        return {"success": True}
    raise HTTPException(status_code=404, detail="聚合组不存在")


@router.post("/alerts/read-all")
async def mark_all_alerts_read(db: Session = Depends(get_db)):
    """全部标记为已读"""
    crud = MonitorCRUD(db)
    count = crud.mark_all_as_read()
    return {"success": True, "count": count}


@router.post("/alerts/clear-all")
async def clear_all_alerts(db: Session = Depends(get_db)):
    """清空所有告警"""
    crud = MonitorCRUD(db)
    count = crud.clear_all_alerts()
    return {"success": True, "message": f"已清空 {count} 条告警"}


@router.get("/search-logs")
async def get_search_logs(
    monitor_id: Optional[int] = Query(None, description="监控ID"),
    limit: int = Query(50, ge=1, le=200, description="返回数量"),
    db: Session = Depends(get_db)
):
    """获取搜索日志列表"""
    crud = SearchLogCRUD(db)
    logs = crud.get_search_logs(monitor_id=monitor_id, limit=limit)

    return {
        "items": [
            {
                "id": log.id,
                "monitor_id": log.monitor_id,
                "keyword": log.keyword,
                "start_time": log.start_time,
                "end_time": log.end_time,
                "status": log.status,
                "products_found": log.products_found,
                "alerts_created": log.alerts_created,
                "error_message": log.error_message,
                "created_at": log.created_at
            }
            for log in logs
        ]
    }


@router.get("/search-logs/{log_id}")
async def get_search_log_detail(log_id: int, db: Session = Depends(get_db)):
    """获取搜索日志详情"""
    crud = SearchLogCRUD(db)
    log = crud.get_search_log(log_id)

    if not log:
        raise HTTPException(status_code=404, detail="日志不存在")

    return {
        "id": log.id,
        "monitor_id": log.monitor_id,
        "keyword": log.keyword,
        "start_time": log.start_time,
        "end_time": log.end_time,
        "status": log.status,
        "products_found": log.products_found,
        "alerts_created": log.alerts_created,
        "error_message": log.error_message,
        "log_content": log.log_content,
        "created_at": log.created_at
    }


@router.get("/search-logs/latest/{monitor_id}")
async def get_latest_search_log(monitor_id: int, db: Session = Depends(get_db)):
    """获取某个监控的最新搜索日志"""
    crud = SearchLogCRUD(db)
    log = crud.get_latest_by_monitor(monitor_id)

    if not log:
        return {"exists": False}

    return {
        "exists": True,
        "id": log.id,
        "monitor_id": log.monitor_id,
        "keyword": log.keyword,
        "start_time": log.start_time,
        "end_time": log.end_time,
        "status": log.status,
        "products_found": log.products_found,
        "alerts_created": log.alerts_created,
        "error_message": log.error_message,
        "created_at": log.created_at
    }
