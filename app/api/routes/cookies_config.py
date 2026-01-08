"""
设置相关 API
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import json
import os
from pathlib import Path

router = APIRouter()

# Cookies 文件路径
COOKIES_FILE = "smzdm_cookies.json"
COOKIES_BACKUP_FILE = "smzdm_cookies.backup.json"


class CookiesRequest(BaseModel):
    cookies: str  # JSON 字符串


@router.get("/api/settings/cookies/status")
async def get_cookies_status():
    """获取 cookies 配置状态"""
    if os.path.exists(COOKIES_FILE):
        try:
            with open(COOKIES_FILE, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            return {
                "success": True,
                "configured": True,
                "count": len(cookies) if isinstance(cookies, list) else 1,
                "message": f"已配置 {len(cookies) if isinstance(cookies, list) else 1} 条 cookies"
            }
        except Exception as e:
            return {
                "success": False,
                "configured": False,
                "message": f"Cookies 文件损坏: {str(e)}"
            }
    else:
        return {
            "success": True,
            "configured": False,
            "count": 0,
            "message": "未配置 cookies"
        }


@router.post("/api/settings/cookies/save")
async def save_cookies(request: CookiesRequest):
    """保存 cookies"""
    try:
        # 验证 JSON 格式
        try:
            cookies = json.loads(request.cookies)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Cookies JSON 格式无效")

        # 验证格式（应该是数组或对象）
        if not isinstance(cookies, (list, dict)):
            raise HTTPException(status_code=400, detail="Cookies 格式错误：应该是数组或对象")

        # 备份旧文件
        if os.path.exists(COOKIES_FILE):
            try:
                import shutil
                shutil.copy2(COOKIES_FILE, COOKIES_BACKUP_FILE)
            except:
                pass

        # 保存新文件
        with open(COOKIES_FILE, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, indent=2, ensure_ascii=False)

        count = len(cookies) if isinstance(cookies, list) else 1

        return {
            "success": True,
            "message": f"成功保存 {count} 条 cookies",
            "count": count
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")


@router.delete("/api/settings/cookies/delete")
async def delete_cookies():
    """删除 cookies"""
    try:
        if os.path.exists(COOKIES_FILE):
            os.remove(COOKIES_FILE)

        return {
            "success": True,
            "message": "Cookies 已删除"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/api/settings/cookies/export")
async def export_cookies():
    """导出当前 cookies（用于备份）"""
    if os.path.exists(COOKIES_FILE):
        try:
            with open(COOKIES_FILE, 'r', encoding='utf-8') as f:
                cookies = json.load(f)

            return {
                "success": True,
                "cookies": cookies,
                "message": "Cookies 导出成功"
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")
    else:
        raise HTTPException(status_code=404, detail="Cookies 文件不存在")
