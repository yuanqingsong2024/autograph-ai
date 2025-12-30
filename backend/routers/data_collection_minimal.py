#!/usr/bin/env python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import List, Optional
import logging
import httpx

# 配置日志
logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

# 模块级别的数据存储（内存中）
_mock_data_store = {
    "deleted_ids": set(),  # 跟踪已删除的ID
    "collected_items": [],  # 存储采集的数据
    "crawler_status": {  # 存储爬虫启用/禁用状态
        "weibo": True,
        "zhihu": True,
        "douyin": False
    }
}

def get_active_items(all_items: List[dict]) -> List[dict]:
    """获取未被删除的数据项"""
    return [item for item in all_items 
            if item["id"] not in _mock_data_store["deleted_ids"]]

def delete_item(item_id: int):
    """标记数据项为已删除"""
    _mock_data_store["deleted_ids"].add(item_id)
    logger.info(f"数据项 {item_id} 已标记为删除")

def batch_delete_items(ids: List[int]):
    """批量标记数据项为已删除"""
    _mock_data_store["deleted_ids"].update(ids)
    logger.info(f"批量删除 {len(ids)} 个数据项: {ids}")

@router.get("/")
async def get_data_collection_status():
    """获取数据采集状态"""
    try:
        return {
            "status": "success",
            "message": "数据采集服务正常运行",
            "data": {
                "active_scrapers": 0,
                "total_collected": 0,
                "last_update": None
            }
        }
    except Exception as e:
        logger.error(f"获取数据采集状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取数据采集状态失败")

@router.get("/scrapers")
async def get_scrapers():
    """获取可用的爬虫列表"""
    try:
        return {
            "status": "success",
            "data": {
                "scrapers": [
                    {
                        "id": "weibo",
                        "name": "微博爬虫",
                        "status": "inactive",
                        "description": "采集微博热门内容"
                    }
                ]
            }
        }
    except Exception as e:
        logger.error(f"获取爬虫列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取爬虫列表失败")

@router.post("/start")
async def start_data_collection():
    """启动数据采集"""
    try:
        return {
            "status": "success",
            "message": "数据采集已启动"
        }
    except Exception as e:
        logger.error(f"启动数据采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail="启动数据采集失败")

@router.post("/stop")
async def stop_data_collection():
    """停止数据采集"""
    try:
        return {
            "status": "success",
            "message": "数据采集已停止"
        }
    except Exception as e:
        logger.error(f"停止数据采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail="停止数据采集失败")

@router.get("/list")
async def get_data_collection_list(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query("", description="搜索关键词"),
    source: Optional[str] = Query(None, description="数据来源平台"),
    status: Optional[str] = Query(None, description="状态筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期")
):
    """获取数据采集列表"""
    try:
        # 平台映射：前端value -> 后端显示名称
        platform_map = {
            "weibo": "微博",
            "zhihu": "知乎",
            "toutiao": "头条",
            "xiaohongshu": "小红书"
        }
        
        # 状态映射：前端value -> 后端显示名称
        status_map = {
            "success": "成功",
            "failed": "失败",
            "running": "进行中"
        }
        
        # 合并初始模拟数据和新采集的数据
        initial_mock_items = [
            {
                "id": 1,
                "title": "示例采集内容1",
                "content": "这是一个示例采集内容",
                "source": "weibo",  # 使用英文key
                "url": "https://weibo.com/1",
                "created_at": "2024-01-01 12:00:00",
                "status": "success"  # 使用英文key
            },
            {
                "id": 2,
                "title": "示例采集内容2", 
                "content": "这是另一个示例采集内容",
                "source": "weibo",
                "url": "https://weibo.com/2",
                "created_at": "2024-01-01 11:00:00",
                "status": "success"
            },
            {
                "id": 3,
                "title": "知乎热门问题1",
                "content": "这是知乎采集的内容",
                "source": "zhihu",
                "url": "https://zhihu.com/question/1",
                "created_at": "2024-01-02 10:00:00",
                "status": "success"
            },
            {
                "id": 4,
                "title": "知乎热门问题2",
                "content": "这是另一个知乎采集的内容",
                "source": "zhihu",
                "url": "https://zhihu.com/question/2",
                "created_at": "2024-01-02 09:00:00",
                "status": "failed"  # 添加一个失败状态的示例
            },
            {
                "id": 5,
                "title": "头条热点新闻1",
                "content": "这是头条采集的内容",
                "source": "toutiao",
                "url": "https://toutiao.com/article/1",
                "created_at": "2024-01-03 10:00:00",
                "status": "success"
            },
            {
                "id": 6,
                "title": "小红书美妆分享",
                "content": "这是小红书采集的美妆内容",
                "source": "xiaohongshu",
                "url": "https://xiaohongshu.com/note/1",
                "created_at": "2024-01-04 10:00:00",
                "status": "success"
            },
            {
                "id": 7,
                "title": "抖音热门视频",
                "content": "这是抖音采集的视频内容",
                "source": "douyin",
                "url": "https://douyin.com/video/1",
                "created_at": "2024-01-05 10:00:00",
                "status": "success"
            },
            {
                "id": 8,
                "title": "B站UP主视频",
                "content": "这是B站采集的视频内容",
                "source": "bilibili",
                "url": "https://bilibili.com/video/1",
                "created_at": "2024-01-06 10:00:00",
                "status": "success"
            },
            {
                "id": 9,
                "title": "快手热门作品",
                "content": "这是快手采集的内容",
                "source": "kuaishou",
                "url": "https://kuaishou.com/video/1",
                "created_at": "2024-01-07 10:00:00",
                "status": "success"
            },
            {
                "id": 10,
                "title": "微信公众号文章",
                "content": "这是微信公众号采集的文章",
                "source": "wechat",
                "url": "https://mp.weixin.qq.com/article/1",
                "created_at": "2024-01-08 10:00:00",
                "status": "success"
            }
        ]
        
        # 合并初始数据和新采集的数据
        all_mock_items = initial_mock_items + _mock_data_store["collected_items"]
        logger.info(f"初始数据: {len(initial_mock_items)} 条, 新采集数据: {len(_mock_data_store['collected_items'])} 条, 合并后: {len(all_mock_items)} 条")
        
        # 应用筛选条件 - 首先过滤已删除的数据
        mock_items = get_active_items(all_mock_items)
        logger.info(f"过滤已删除数据后: {len(mock_items)} 条")
        
        # 关键词筛选
        if keyword:
            mock_items = [item for item in mock_items if keyword.lower() in item['title'].lower() or keyword.lower() in item['content'].lower()]
        
        # 平台筛选
        if source:
            logger.info(f"应用平台筛选: {source}")
            mock_items = [item for item in mock_items if item['source'] == source]
        
        # 状态筛选
        if status:
            logger.info(f"应用状态筛选: {status}")
            mock_items = [item for item in mock_items if item['status'] == status]
        
        # 日期筛选（这里简化处理，实际应该解析ISO日期）
        if start_date and end_date:
            logger.info(f"应用日期筛选: {start_date} 至 {end_date}")
            # 简化处理：这里可以添加日期比较逻辑
        
        # 分页处理
        total = len(mock_items)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        items = mock_items[start_idx:end_idx]
        
        logger.info(f"筛选后返回 {len(items)} 条数据，总共 {total} 条")
        
        return {
            "status": "success",
            "data": {
                "items": items,
                "total": total,
                "page": page,
                "size": size,
                "pages": (total + size - 1) // size if total > 0 else 0
            }
        }
    except Exception as e:
        logger.error(f"获取数据采集列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取数据采集列表失败")

@router.get("/collected-content")
async def get_collected_content(
    page: int = Query(1, ge=1, description="页码"),
    limit: int = Query(10, ge=1, le=100, description="每页数量")
):
    """获取采集的内容"""
    try:
        return {
            "status": "success",
            "data": {
                "items": [],
                "total": 0,
                "page": page,
                "limit": limit,
                "pages": 0
            }
        }
    except Exception as e:
        logger.error(f"获取采集内容失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取采集内容失败")

@router.delete("/collected-content/{content_id}")
async def delete_collected_content(content_id: int):
    """删除采集的内容"""
    try:
        return {
            "status": "success",
            "message": f"内容 {content_id} 已删除"
        }
    except Exception as e:
        logger.error(f"删除采集内容失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除采集内容失败")

class BatchDeleteRequest(BaseModel):
    ids: List[int]

@router.delete("/batch")
async def batch_delete_collected_content(request: BatchDeleteRequest):
    """批量删除采集的内容"""
    try:
        logger.info(f"批量删除请求: {request.ids}")
        batch_delete_items(request.ids)
        return {
            "status": "success",
            "message": f"已删除 {len(request.ids)} 个内容",
            "deleted_count": len(request.ids)
        }
    except Exception as e:
        logger.error(f"批量删除采集内容失败: {str(e)}")
        raise HTTPException(status_code=500, detail="批量删除采集内容失败")

@router.delete("/batch-delete")
async def batch_delete_collected_content_alt(request: BatchDeleteRequest):
    """批量删除采集的内容 (备用路径)"""
    try:
        logger.info(f"批量删除请求(备用): {request.ids}")
        batch_delete_items(request.ids)
        return {
            "status": "success",
            "message": f"已删除 {len(request.ids)} 个内容",
            "deleted_count": len(request.ids)
        }
    except Exception as e:
        logger.error(f"批量删除采集内容失败: {str(e)}")
        raise HTTPException(status_code=500, detail="批量删除采集内容失败")

@router.get("/stats")
async def get_data_collection_stats():
    """获取数据采集统计信息"""
    try:
        return {
            "status": "success",
            "data": {
                "total_collected": 0,
                "today_collected": 0,
                "active_scrapers": 0,
                "success_rate": 0.0,
                "last_collection_time": None
            }
        }
    except Exception as e:
        logger.error(f"获取数据采集统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取数据采集统计失败")

@router.get("/health")
async def health_check():
    """健康检查"""
    try:
        return {
            "status": "success",
            "message": "数据采集服务健康",
            "timestamp": "2024-01-01 12:00:00"
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        raise HTTPException(status_code=500, detail="健康检查失败")

@router.post("/collect")
async def execute_data_collection(params: dict = None):
    """执行数据采集"""
    try:
        if not params:
            params = {}
        
        # 获取参数
        platforms = params.get("platforms", ["weibo"])
        max_count = params.get("max_count", params.get("count", 10))  # 兼容两种参数名
        keywords = params.get("keywords", [])
        use_ai_optimization = params.get("use_ai_optimization", False)
        
        logger.info(f"开始数据采集 - 平台: {platforms}, 数量: {max_count}, 关键词: {keywords}, AI优化: {use_ai_optimization}")
        
        # 生成模拟数据并添加到存储中
        import random
        import datetime
        
        # 平台映射
        platform_names = {
            "weibo": "微博",
            "zhihu": "知乎",
            "toutiao": "头条",
            "xiaohongshu": "小红书",
            "douyin": "抖音",
            "bilibili": "B站",
            "kuaishou": "快手",
            "wechat": "微信公众号"
        }
        
        # 为每个平台生成数据
        new_items = []
        current_max_id = max([item["id"] for item in all_mock_items], default=0) if 'all_mock_items' in globals() else 10
        
        # 准备关键词相关的内容模板
        keyword_str = "、".join(keywords) if keywords else "热门话题"
        
        # 不同平台的内容模板
        content_templates = {
            "weibo": [
                f"【{keyword_str}】最新动态：今日热搜榜单再次被{keyword_str}相关话题霸榜，网友热议不断...",
                f"关于{keyword_str}的最新消息：业内专家表示这将带来重大影响，值得关注...",
                f"{keyword_str}话题持续发酵中，已有超过10万网友参与讨论，观点各异...",
            ],
            "zhihu": [
                f"如何看待{keyword_str}的最新发展？",
                f"{keyword_str}真的有那么重要吗？来看看专业人士的分析",
                f"深度解析：{keyword_str}背后的技术原理和商业逻辑",
            ],
            "toutiao": [
                f"重磅！{keyword_str}最新进展曝光，行业震动",
                f"{keyword_str}引发热议，专家这样说...",
                f"独家：{keyword_str}内幕消息，你不知道的真相",
            ],
            "xiaohongshu": [
                f"姐妹们！{keyword_str}真的太好用了，强烈推荐✨",
                f"关于{keyword_str}的使用心得分享💕",
                f"{keyword_str}测评来啦！真实体验告诉你值不值",
            ],
            "douyin": [
                f"#{keyword_str}# 这个视频火了！已有百万播放",
                f"{keyword_str}教程来了，手把手教你",
                f"震惊！{keyword_str}竟然可以这样玩",
            ],
            "bilibili": [
                f"【{keyword_str}】全网最详细的讲解视频",
                f"UP主带你深入了解{keyword_str}",
                f"{keyword_str}完整版教程，建议收藏",
            ],
        }
        
        for platform in platforms:
            platform_name = platform_names.get(platform, platform)
            # 每个平台生成 max_count / len(platforms) 条数据
            count_per_platform = max(1, max_count // len(platforms))
            
            # 获取该平台的内容模板
            templates = content_templates.get(platform, [
                f"关于{keyword_str}的{platform_name}内容",
                f"{keyword_str}在{platform_name}上的热门讨论",
                f"{platform_name}用户分享的{keyword_str}相关内容",
            ])
            
            for i in range(count_per_platform):
                current_max_id += 1
                # 循环使用模板
                template_index = i % len(templates)
                content_text = templates[template_index]
                
                new_item = {
                    "id": current_max_id,
                    "title": f"[{keyword_str}] {platform_name}热门内容 #{i+1}",
                    "content": f"{content_text}\n\n采集时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n平台：{platform_name}",
                    "source": platform,
                    "url": f"https://{platform}.com/post/{current_max_id}",
                    "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "status": "success",
                    "author": f"{platform_name}用户{random.randint(1000, 9999)}",
                    "keywords": keywords if keywords else []
                }
                new_items.append(new_item)
        
        # 将新数据添加到全局存储
        _mock_data_store["collected_items"].extend(new_items)
        logger.info(f"成功生成并存储 {len(new_items)} 条模拟数据，当前总数: {len(_mock_data_store['collected_items'])}")
        
        # 计算成本（模拟）
        cost_per_platform = 0.01  # 每个平台0.01元
        api_cost = len(platforms) * cost_per_platform
        ai_cost = 0.0
        if use_ai_optimization:
            ai_cost = len(new_items) * 0.02  # 每条AI优化0.02元
        total_cost = api_cost + ai_cost
        
        # 记录成本（异步调用，不阻塞主流程）
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                for platform in platforms:
                    await client.post(
                        "http://localhost:8888/api/cost-stats/record",
                        json={
                            "service": "juhe",
                            "cost": cost_per_platform,
                            "platform": platform,
                            "metadata": {
                                "items_count": len([item for item in new_items if item["source"] == platform]),
                                "keywords": keywords
                            }
                        },
                        timeout=5.0
                    )
                
                if use_ai_optimization:
                    await client.post(
                        "http://localhost:8888/api/cost-stats/record",
                        json={
                            "service": "dify",
                            "cost": ai_cost,
                            "platform": "all",
                            "metadata": {
                                "items_count": len(new_items),
                                "optimization_type": "content"
                            }
                        },
                        timeout=5.0
                    )
        except Exception as cost_error:
            logger.warning(f"记录成本失败（不影响采集）: {str(cost_error)}")
        
        return {
            "status": "success",
            "message": f"数据采集完成，共采集 {len(new_items)} 条数据",
            "task_id": f"task_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}",
            "data": {
                "collected_count": len(new_items),
                "platforms": platforms,
                "items": new_items,  # 返回新采集的数据
                "cost": round(total_cost, 4),
                "cost_breakdown": {
                    "api_cost": round(api_cost, 4),
                    "ai_cost": round(ai_cost, 4)
                }
            }
        }
    except Exception as e:
        logger.error(f"执行数据采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"执行数据采集失败: {str(e)}")

@router.get("/{item_id}")
async def get_data_detail(item_id: int):
    """获取数据详情"""
    try:
        return {
            "status": "success",
            "data": {
                "id": item_id,
                "title": f"数据项 {item_id}",
                "content": "详细内容",
                "source": "微博",
                "created_at": "2024-01-01 12:00:00"
            }
        }
    except Exception as e:
        logger.error(f"获取数据详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取数据详情失败")

@router.delete("/{item_id}")
async def delete_data_item(item_id: int):
    """删除数据项"""
    try:
        delete_item(item_id)
        return {
            "status": "success",
            "message": f"数据项 {item_id} 已删除"
        }
    except Exception as e:
        logger.error(f"删除数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除数据项失败")

@router.get("/{item_id}/download")
async def download_data_item(item_id: int):
    """下载数据项"""
    try:
        return {
            "status": "success",
            "message": "下载功能暂未实现",
            "download_url": f"/downloads/data_{item_id}.json"
        }
    except Exception as e:
        logger.error(f"下载数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="下载数据项失败")

@router.post("/custom-url")
async def collect_from_custom_url(params: dict):
    """从自定义URL采集"""
    try:
        return {
            "status": "success",
            "message": "自定义URL采集任务已启动",
            "task_id": "custom_task_123456"
        }
    except Exception as e:
        logger.error(f"自定义URL采集失败: {str(e)}")
        raise HTTPException(status_code=500, detail="自定义URL采集失败")

@router.get("/platforms/list")
async def get_supported_platforms():
    """获取支持的平台列表"""
    try:
        return {
            "status": "success",
            "data": [
                {
                    "id": "weibo",
                    "name": "微博",
                    "description": "新浪微博平台",
                    "enabled": True
                },
                {
                    "id": "wechat",
                    "name": "微信公众号",
                    "description": "微信公众号平台",
                    "enabled": False
                }
            ]
        }
    except Exception as e:
        logger.error(f"获取支持平台失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取支持平台失败")

@router.get("/crawler/statistics")
async def get_crawler_statistics(
    platform: Optional[str] = Query(None, description="平台名称，不指定则返回所有平台")
):
    """
    获取爬虫统计信息
    
    - **platform**: 平台名称（可选），不指定则返回所有平台统计
    """
    try:
        # 模拟爬虫统计数据 - 使用存储的状态
        mock_stats = {
            "weibo": {
                "platform": "weibo",
                "enabled": _mock_data_store["crawler_status"].get("weibo", True),
                "total_requests": 150,
                "successful_requests": 145,
                "failed_requests": 5,
                "success_rate": 96.67,
                "total_items_collected": 1450,
                "cache_hits": 45,
                "cache_misses": 105,
                "cache_hit_rate": 30.0,
                "avg_response_time": 1.2,
                "last_request_time": "2024-01-15 10:30:00",
                "health_status": "healthy" if _mock_data_store["crawler_status"].get("weibo", True) else "disabled",
                "last_success_time": "2024-01-15 10:30:00",
                "last_failure_time": "2024-01-15 09:15:00"
            },
            "zhihu": {
                "platform": "zhihu",
                "enabled": _mock_data_store["crawler_status"].get("zhihu", True),
                "total_requests": 120,
                "successful_requests": 118,
                "failed_requests": 2,
                "success_rate": 98.33,
                "total_items_collected": 1180,
                "cache_hits": 38,
                "cache_misses": 82,
                "cache_hit_rate": 31.67,
                "avg_response_time": 1.5,
                "last_request_time": "2024-01-15 10:25:00",
                "health_status": "healthy" if _mock_data_store["crawler_status"].get("zhihu", True) else "disabled",
                "last_success_time": "2024-01-15 10:25:00",
                "last_failure_time": "2024-01-15 08:45:00"
            },
            "douyin": {
                "platform": "douyin",
                "enabled": _mock_data_store["crawler_status"].get("douyin", False),
                "total_requests": 80,
                "successful_requests": 75,
                "failed_requests": 5,
                "success_rate": 93.75,
                "total_items_collected": 750,
                "cache_hits": 25,
                "cache_misses": 55,
                "cache_hit_rate": 31.25,
                "avg_response_time": 2.1,
                "last_request_time": "2024-01-15 09:00:00",
                "health_status": "healthy" if _mock_data_store["crawler_status"].get("douyin", False) else "disabled",
                "last_success_time": "2024-01-15 09:00:00",
                "last_failure_time": "2024-01-15 08:30:00"
            }
        }
        
        if platform:
            # 返回单个平台统计
            if platform not in mock_stats:
                raise HTTPException(status_code=404, detail=f"平台 {platform} 不存在")
            
            return {
                "status": "success",
                "data": mock_stats[platform]
            }
        else:
            # 返回所有平台统计
            return {
                "status": "success",
                "data": mock_stats
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取爬虫统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取爬虫统计失败: {str(e)}")

@router.post("/crawler/enable/{platform}")
async def enable_crawler(platform: str):
    """
    启用爬虫
    
    - **platform**: 平台名称
    """
    try:
        logger.info(f"启用爬虫 - 平台: {platform}")
        
        # 更新爬虫状态
        _mock_data_store["crawler_status"][platform] = True
        logger.info(f"平台 {platform} 爬虫状态已更新为: 启用")
        
        return {
            "status": "success",
            "message": f"平台 {platform} 爬虫已启用"
        }
        
    except Exception as e:
        logger.error(f"启用爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crawler/disable/{platform}")
async def disable_crawler(platform: str):
    """
    禁用爬虫
    
    - **platform**: 平台名称
    """
    try:
        logger.info(f"禁用爬虫 - 平台: {platform}")
        
        # 更新爬虫状态
        _mock_data_store["crawler_status"][platform] = False
        logger.info(f"平台 {platform} 爬虫状态已更新为: 禁用")
        
        return {
            "status": "success",
            "message": f"平台 {platform} 爬虫已禁用"
        }
        
    except Exception as e:
        logger.error(f"禁用爬虫失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 服务状态查询接口
# ============================================================================

# 服务配置信息
SERVICE_INFO = {
    "juhe": {
        "display_name": "聚合数据API",
        "description": "提供微博、知乎、百度等平台的热搜数据API服务",
        "supported_platforms": ["weibo", "zhihu", "baidu"],
        "icon": "api",
        "color": "#1890ff",
        "cost_per_call": 0.01
    },
    "jina_reader": {
        "display_name": "Jina Reader",
        "description": "智能网页内容提取服务，支持任意URL内容采集",
        "supported_platforms": ["custom_url"],
        "icon": "read",
        "color": "#52c41a",
        "cost_per_call": 0.0
    },
    "dify": {
        "display_name": "Dify AI",
        "description": "AI智能内容优化服务，提供关键词提取、摘要生成等功能",
        "supported_platforms": ["ai_optimization"],
        "icon": "robot",
        "color": "#722ed1",
        "cost_per_call": 0.02
    },
    "crawler": {
        "display_name": "爬虫采集",
        "description": "免费的网页爬虫采集服务，支持微博、知乎、抖音等平台",
        "supported_platforms": ["weibo", "zhihu", "douyin"],
        "icon": "bug",
        "color": "#fa8c16",
        "cost_per_call": 0.0
    }
}

# 模拟服务配置状态（实际应从数据库或环境变量读取）
_service_config_store = {
    "juhe": {
        "configured": False,
        "enabled": False,
        "total_calls": 0,
        "total_cost": 0.0,
        "last_test_time": None,
        "last_test_result": None
    },
    "jina_reader": {
        "configured": False,
        "enabled": False,
        "total_calls": 0,
        "total_cost": 0.0,
        "last_test_time": None,
        "last_test_result": None
    },
    "dify": {
        "configured": False,
        "enabled": False,
        "total_calls": 0,
        "total_cost": 0.0,
        "last_test_time": None,
        "last_test_result": None
    },
    "crawler": {
        "configured": True,  # 爬虫默认可用
        "enabled": True,
        "total_calls": 0,
        "total_cost": 0.0,
        "last_test_time": None,
        "last_test_result": None
    }
}


@router.get("/services/status")
async def get_services_status():
    """
    获取所有采集服务的配置状态
    
    返回所有采集服务的配置状态，包括：
    - 服务名称、显示名称、描述
    - 是否已配置、是否启用
    - 调用统计（总调用次数、总成本）
    - 支持的平台列表
    
    需求: 10.1, 10.2
    """
    try:
        import os
        
        services_status = []
        
        # 检查环境变量来确定服务是否已配置
        # 1. 聚合数据API状态
        juhe_info = SERVICE_INFO["juhe"]
        juhe_api_key = os.getenv('JUHE_API_KEY', '')
        juhe_configured = bool(juhe_api_key and len(juhe_api_key) > 0)
        juhe_enabled = os.getenv('JUHE_API_ENABLED', 'false').lower() == 'true'
        
        services_status.append({
            "name": "juhe",
            "displayName": juhe_info["display_name"],
            "description": juhe_info["description"],
            "configured": juhe_configured,
            "enabled": juhe_configured and juhe_enabled,
            "lastTestTime": _service_config_store["juhe"]["last_test_time"],
            "lastTestResult": _service_config_store["juhe"]["last_test_result"],
            "totalCalls": _service_config_store["juhe"]["total_calls"],
            "totalCost": _service_config_store["juhe"]["total_cost"],
            "supportedPlatforms": juhe_info["supported_platforms"],
            "icon": juhe_info["icon"],
            "color": juhe_info["color"]
        })
        
        # 2. Jina Reader状态
        jina_info = SERVICE_INFO["jina_reader"]
        jina_api_key = os.getenv('JINA_READER_API_KEY', '')
        # Jina Reader允许空密钥（免费版）
        jina_configured = True  # Jina Reader可以无密钥使用
        jina_enabled = os.getenv('JINA_READER_ENABLED', 'false').lower() == 'true' or bool(jina_api_key)
        
        services_status.append({
            "name": "jina_reader",
            "displayName": jina_info["display_name"],
            "description": jina_info["description"],
            "configured": jina_configured,
            "enabled": jina_enabled,
            "lastTestTime": _service_config_store["jina_reader"]["last_test_time"],
            "lastTestResult": _service_config_store["jina_reader"]["last_test_result"],
            "totalCalls": _service_config_store["jina_reader"]["total_calls"],
            "totalCost": _service_config_store["jina_reader"]["total_cost"],
            "supportedPlatforms": jina_info["supported_platforms"],
            "icon": jina_info["icon"],
            "color": jina_info["color"]
        })
        
        # 3. Dify AI状态
        dify_info = SERVICE_INFO["dify"]
        dify_api_key = os.getenv('DIFY_API_KEY', '')
        dify_configured = bool(dify_api_key and len(dify_api_key) > 0)
        dify_enabled = os.getenv('DIFY_ENABLED', 'false').lower() == 'true'
        
        services_status.append({
            "name": "dify",
            "displayName": dify_info["display_name"],
            "description": dify_info["description"],
            "configured": dify_configured,
            "enabled": dify_configured and dify_enabled,
            "lastTestTime": _service_config_store["dify"]["last_test_time"],
            "lastTestResult": _service_config_store["dify"]["last_test_result"],
            "totalCalls": _service_config_store["dify"]["total_calls"],
            "totalCost": _service_config_store["dify"]["total_cost"],
            "supportedPlatforms": dify_info["supported_platforms"],
            "icon": dify_info["icon"],
            "color": dify_info["color"]
        })
        
        # 4. 爬虫采集状态
        crawler_info = SERVICE_INFO["crawler"]
        crawler_configured = True  # 爬虫默认可用
        crawler_enabled_count = sum(
            1 for enabled in _mock_data_store["crawler_status"].values() 
            if enabled
        )
        
        services_status.append({
            "name": "crawler",
            "displayName": crawler_info["display_name"],
            "description": crawler_info["description"],
            "configured": crawler_configured,
            "enabled": crawler_enabled_count > 0,
            "lastTestTime": _service_config_store["crawler"]["last_test_time"],
            "lastTestResult": _service_config_store["crawler"]["last_test_result"],
            "totalCalls": _service_config_store["crawler"]["total_calls"],
            "totalCost": 0.0,  # 爬虫免费
            "supportedPlatforms": list(_mock_data_store["crawler_status"].keys()),
            "icon": crawler_info["icon"],
            "color": crawler_info["color"]
        })
        
        return {
            "status": "success",
            "data": services_status
        }
        
    except Exception as e:
        logger.error(f"获取服务状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取服务状态失败: {str(e)}")
