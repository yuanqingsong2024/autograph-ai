"""
智能推荐服务
提供个性化内容推荐、热点话题推荐等功能
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
from collections import defaultdict


class RecommendationService:
    """推荐服务"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        
        # 推荐权重配置
        self.weights = {
            'history': 0.3,  # 历史行为
            'trending': 0.4,  # 热点话题
            'collaborative': 0.2,  # 协同过滤
            'quality': 0.1  # 内容质量
        }
    
    async def get_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        category: Optional[str] = None,
        refresh: bool = False
    ) -> List[Dict[str, Any]]:
        """
        获取个性化推荐
        
        Args:
            user_id: 用户ID
            limit: 返回数量
            category: 分类筛选
            refresh: 是否刷新推荐
        
        Returns:
            推荐列表
        """
        # 获取用户画像
        profile = await self.get_user_profile(user_id)
        
        # 判断是否为新用户（冷启动）
        is_new_user = profile['total_contents'] < 3
        
        if is_new_user:
            # 新用户策略：主要基于热点话题
            recommendations = await self._cold_start_recommendations(
                user_id, limit, category
            )
        else:
            # 老用户策略：综合推荐
            recommendations = await self._personalized_recommendations(
                user_id, profile, limit, category
            )
        
        # 记录推荐日志
        await self._log_recommendations(user_id, recommendations)
        
        return recommendations
    
    async def _cold_start_recommendations(
        self,
        user_id: int,
        limit: int,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        冷启动推荐（新用户）
        主要基于热点话题和平台热门内容
        """
        # 获取热点话题（权重70%）
        trending_topics = await self.get_trending_topics(
            limit=int(limit * 0.7),
            category=category
        )
        
        # 获取推荐话题（权重30%）
        featured_topics = await self._get_featured_topics(
            limit=int(limit * 0.3),
            category=category
        )
        
        # 合并并排序
        all_topics = trending_topics + featured_topics
        all_topics.sort(key=lambda x: x['score'], reverse=True)
        
        return all_topics[:limit]
    
    async def _personalized_recommendations(
        self,
        user_id: int,
        profile: Dict[str, Any],
        limit: int,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        个性化推荐（老用户）
        综合多个维度计算推荐分数
        """
        # 获取候选话题
        candidates = await self._get_candidate_topics(category)
        
        # 计算每个话题的推荐分数
        scored_topics = []
        for topic in candidates:
            score_details = await self._calculate_recommendation_score(
                user_id, profile, topic
            )
            
            scored_topics.append({
                **topic,
                'score': score_details['total_score'],
                'reason': score_details['reason']
            })
        
        # 排序并应用多样性
        scored_topics.sort(key=lambda x: x['score'], reverse=True)
        diverse_topics = self._ensure_diversity(scored_topics, limit)
        
        return diverse_topics
    
    async def _calculate_recommendation_score(
        self,
        user_id: int,
        profile: Dict[str, Any],
        topic: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        计算推荐分数
        """
        # 1. 历史行为分数
        history_score = await self._calculate_history_score(
            user_id, profile, topic
        )
        
        # 2. 热点话题分数
        trending_score = self._calculate_trending_score(topic)
        
        # 3. 协同过滤分数
        collaborative_score = await self._calculate_collaborative_score(
            user_id, topic
        )
        
        # 4. 质量评估分数
        quality_score = await self._calculate_quality_score(topic)
        
        # 综合计算
        total_score = (
            history_score * self.weights['history'] +
            trending_score * self.weights['trending'] +
            collaborative_score * self.weights['collaborative'] +
            quality_score * self.weights['quality']
        )
        
        return {
            'total_score': round(total_score, 2),
            'reason': {
                'history': round(history_score, 2),
                'trending': round(trending_score, 2),
                'collaborative': round(collaborative_score, 2),
                'quality': round(quality_score, 2)
            }
        }
    
    async def _calculate_history_score(
        self,
        user_id: int,
        profile: Dict[str, Any],
        topic: Dict[str, Any]
    ) -> float:
        """
        计算历史行为分数
        """
        score = 0.0
        
        # 分类匹配度
        category_prefs = profile.get('category_preferences', {})
        if topic['category'] in category_prefs:
            score += category_prefs[topic['category']] * 40
        
        # 关键词匹配度
        keywords = topic.get('keywords', [])
        if keywords:
            # 获取用户历史内容的关键词
            user_keywords = await self._get_user_keywords(user_id)
            match_count = sum(1 for kw in keywords if kw in user_keywords)
            if user_keywords:
                score += (match_count / len(user_keywords)) * 30
        
        # 时间相关性
        time_pattern = profile.get('creation_time_pattern', {})
        current_hour = datetime.now().hour
        if 6 <= current_hour < 12:
            time_key = 'morning'
        elif 12 <= current_hour < 18:
            time_key = 'afternoon'
        else:
            time_key = 'evening'
        
        if time_key in time_pattern:
            score += time_pattern[time_key] * 30
        
        return min(100, score)
    
    def _calculate_trending_score(self, topic: Dict[str, Any]) -> float:
        """
        计算热点话题分数
        """
        heat_index = topic.get('heat_index', 0)
        
        # 时效性计算
        trending_at = topic.get('trending_at')
        if trending_at:
            if isinstance(trending_at, str):
                trending_at = datetime.fromisoformat(trending_at)
            
            hours_ago = (datetime.now() - trending_at).total_seconds() / 3600
            
            # 24小时内的话题得分最高
            if hours_ago < 24:
                timeliness = 1.0
            elif hours_ago < 48:
                timeliness = 0.8
            elif hours_ago < 72:
                timeliness = 0.6
            else:
                timeliness = 0.4
        else:
            timeliness = 0.5
        
        # 综合分数
        score = heat_index * 0.6 + timeliness * 100 * 0.4
        
        return min(100, score)
    
    async def _calculate_collaborative_score(
        self,
        user_id: int,
        topic: Dict[str, Any]
    ) -> float:
        """
        计算协同过滤分数
        """
        # 获取相似用户
        similar_users = await self._get_similar_users(user_id, limit=10)
        
        if not similar_users:
            return 50.0  # 默认分数
        
        # 计算相似用户对该话题的使用情况
        topic_id = topic['id']
        usage_count = 0
        
        for similar_user in similar_users:
            query = """
                SELECT COUNT(*) as count
                FROM topic_usage_logs
                WHERE user_id = ? AND topic_id = ? AND success = 1
            """
            result = self.db.execute_query(query, [similar_user['user_id'], topic_id])
            if result and result[0]['count'] > 0:
                usage_count += 1
        
        # 计算分数
        score = (usage_count / len(similar_users)) * 100
        
        return score
    
    async def _calculate_quality_score(self, topic: Dict[str, Any]) -> float:
        """
        计算质量评估分数
        """
        # 基于话题的历史表现
        topic_id = topic['id']
        
        query = """
            SELECT 
                COUNT(*) as usage_count,
                AVG(CASE WHEN success = 1 THEN 1.0 ELSE 0.0 END) as success_rate
            FROM topic_usage_logs
            WHERE topic_id = ?
        """
        
        result = self.db.execute_query(query, [topic_id])
        
        if result and result[0]['usage_count'] > 0:
            usage_count = result[0]['usage_count']
            success_rate = result[0]['success_rate']
            
            # 使用次数越多，成功率越高，分数越高
            popularity_score = min(usage_count / 10, 1.0) * 50
            quality_score = success_rate * 50
            
            return popularity_score + quality_score
        
        return 50.0  # 默认分数
    
    async def get_trending_topics(
        self,
        limit: int = 10,
        source: Optional[str] = None,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取热点话题
        """
        conditions = ["status = 'active'"]
        params = []
        
        if source:
            conditions.append("source = ?")
            params.append(source)
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        
        # 确保话题未过期
        conditions.append("(expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)")
        
        where_clause = " AND ".join(conditions)
        
        query = f"""
            SELECT 
                id, title, description, category, source,
                heat_index, rank_position, trend,
                keywords, related_topics, tags,
                trending_at, created_at
            FROM trending_topics
            WHERE {where_clause}
            ORDER BY heat_index DESC, trending_at DESC
            LIMIT ?
        """
        
        topics = self.db.execute_query(query, params + [limit])
        
        # 解析 JSON 字段
        for topic in topics:
            for field in ['keywords', 'related_topics', 'tags']:
                if topic.get(field):
                    try:
                        topic[field] = json.loads(topic[field])
                    except Exception:
                        topic[field] = []
            
            # 添加推荐分数和理由
            topic['score'] = topic['heat_index']
            topic['reason'] = {
                'type': 'trending',
                'heat_index': topic['heat_index'],
                'trend': topic['trend']
            }
        
        return topics
    
    async def _get_featured_topics(
        self,
        limit: int,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取推荐话题
        """
        conditions = ["status = 'active'", "is_featured = 1"]
        params = []
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        
        where_clause = " AND ".join(conditions)
        
        query = f"""
            SELECT 
                id, title, description, category, source,
                heat_index, keywords, tags, trending_at
            FROM trending_topics
            WHERE {where_clause}
            ORDER BY heat_index DESC
            LIMIT ?
        """
        
        topics = self.db.execute_query(query, params + [limit])
        
        for topic in topics:
            for field in ['keywords', 'tags']:
                if topic.get(field):
                    try:
                        topic[field] = json.loads(topic[field])
                    except Exception:
                        topic[field] = []
            
            topic['score'] = topic['heat_index'] * 0.9  # 稍微降低推荐话题的分数
            topic['reason'] = {'type': 'featured'}
        
        return topics
    
    async def _get_candidate_topics(
        self,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取候选话题
        """
        conditions = ["status = 'active'"]
        params = []
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        
        # 获取最近7天的话题
        from backend.core.sql_time import utc_ago
        conditions.append("trending_at >= ?")
        params.append(utc_ago(days=7))
        
        where_clause = " AND ".join(conditions)
        
        query = f"""
            SELECT 
                id, title, description, category, source,
                heat_index, trend, keywords, tags, trending_at
            FROM trending_topics
            WHERE {where_clause}
            ORDER BY trending_at DESC
            LIMIT 50
        """
        
        topics = self.db.execute_query(query, params)
        
        for topic in topics:
            for field in ['keywords', 'tags']:
                if topic.get(field):
                    try:
                        topic[field] = json.loads(topic[field])
                    except Exception:
                        topic[field] = []
        
        return topics
    
    def _ensure_diversity(
        self,
        topics: List[Dict[str, Any]],
        limit: int
    ) -> List[Dict[str, Any]]:
        """
        确保推荐结果的多样性
        """
        if len(topics) <= limit:
            return topics
        
        selected = []
        category_count = defaultdict(int)
        source_count = defaultdict(int)
        
        for topic in topics:
            if len(selected) >= limit:
                break
            
            category = topic.get('category', 'unknown')
            source = topic.get('source', 'unknown')
            
            # 检查多样性约束
            if category_count[category] >= limit * 0.4:  # 同一分类不超过40%
                continue
            if source_count[source] >= limit * 0.5:  # 同一来源不超过50%
                continue
            
            selected.append(topic)
            category_count[category] += 1
            source_count[source] += 1
        
        # 如果还没达到limit，补充剩余的
        if len(selected) < limit:
            for topic in topics:
                if topic not in selected:
                    selected.append(topic)
                    if len(selected) >= limit:
                        break
        
        return selected
    
    async def get_user_profile(self, user_id: int) -> Dict[str, Any]:
        """
        获取用户画像
        """
        query = """
            SELECT *
            FROM user_profiles
            WHERE user_id = ?
        """
        
        result = self.db.execute_query(query, [user_id])
        
        if result:
            profile = result[0]
            
            # 解析 JSON 字段
            for field in ['content_type_preferences', 'platform_preferences', 
                         'category_preferences', 'creation_time_pattern']:
                if profile.get(field):
                    try:
                        profile[field] = json.loads(profile[field])
                    except Exception:
                        profile[field] = {}
            
            return profile
        
        # 返回默认画像
        return {
            'user_id': user_id,
            'content_type_preferences': {},
            'platform_preferences': {},
            'category_preferences': {},
            'creation_time_pattern': {},
            'total_contents': 0,
            'total_published': 0,
            'avg_content_quality': 0.0,
            'active_days': 0
        }
    
    async def update_user_profile(self, user_id: int) -> None:
        """
        更新用户画像
        基于用户的历史行为分析
        """
        # 分析内容类型偏好
        type_prefs = await self._analyze_content_type_preferences(user_id)
        
        # 分析平台偏好
        platform_prefs = await self._analyze_platform_preferences(user_id)
        
        # 分析分类偏好
        category_prefs = await self._analyze_category_preferences(user_id)
        
        # 分析创作时间规律
        time_pattern = await self._analyze_creation_time_pattern(user_id)
        
        # 计算统计数据
        stats = await self._calculate_user_statistics(user_id)
        
        # 更新或插入用户画像
        # QA R5 BUG-027: INSERT OR REPLACE 仅 SQLite 支持（且 user_profiles 无 user_id 唯一约束，
        # 原写法会不断插入新行）；改为可移植的“先按 user_id 更新、无则插入”
        now_iso = datetime.now().isoformat()
        values = [
            json.dumps(type_prefs),
            json.dumps(platform_prefs),
            json.dumps(category_prefs),
            json.dumps(time_pattern),
            stats['total_contents'],
            stats['total_published'],
            stats['avg_quality'],
            stats['active_days'],
            now_iso,
            now_iso,
        ]
        updated = self.db.execute_update("""
            UPDATE user_profiles SET
                content_type_preferences = ?, platform_preferences = ?,
                category_preferences = ?, creation_time_pattern = ?,
                total_contents = ?, total_published = ?, avg_content_quality = ?,
                active_days = ?, last_active_at = ?, profile_updated_at = ?
            WHERE user_id = ?
        """, values + [user_id])
        if not updated:
            self.db.execute_update("""
                INSERT INTO user_profiles (
                    content_type_preferences, platform_preferences,
                    category_preferences, creation_time_pattern,
                    total_contents, total_published, avg_content_quality,
                    active_days, last_active_at, profile_updated_at, user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, values + [user_id])

    async def _analyze_content_type_preferences(
        self,
        user_id: int
    ) -> Dict[str, float]:
        """
        分析内容类型偏好
        """
        query = """
            SELECT content_type, COUNT(*) as count
            FROM generated_contents
            WHERE user_id = ?
            GROUP BY content_type
        """
        
        results = self.db.execute_query(query, [user_id])
        
        if not results:
            return {}
        
        total = sum(r['count'] for r in results)
        preferences = {
            r['content_type']: round(r['count'] / total, 2)
            for r in results if r['content_type']
        }
        
        return preferences
    
    async def _analyze_platform_preferences(
        self,
        user_id: int
    ) -> Dict[str, float]:
        """
        分析平台偏好
        """
        query = """
            SELECT platform, COUNT(*) as count
            FROM generated_contents
            WHERE user_id = ?
            GROUP BY platform
        """
        
        results = self.db.execute_query(query, [user_id])
        
        if not results:
            return {}
        
        total = sum(r['count'] for r in results)
        preferences = {
            r['platform']: round(r['count'] / total, 2)
            for r in results if r['platform']
        }
        
        return preferences
    
    async def _analyze_category_preferences(
        self,
        user_id: int
    ) -> Dict[str, float]:
        """
        分析分类偏好
        """
        # 基于使用的模板分类
        query = """
            SELECT c.name as category, COUNT(*) as count
            FROM template_usage_logs t
            JOIN content_templates ct ON t.template_id = ct.id
            JOIN template_categories c ON ct.category_id = c.id
            WHERE t.user_id = ? AND t.success = 1
            GROUP BY c.name
        """
        
        results = self.db.execute_query(query, [user_id])
        
        if not results:
            return {}
        
        total = sum(r['count'] for r in results)
        preferences = {
            r['category']: round(r['count'] / total, 2)
            for r in results
        }
        
        return preferences
    
    async def _analyze_creation_time_pattern(
        self,
        user_id: int
    ) -> Dict[str, float]:
        """
        分析创作时间规律
        """
        query = """
            SELECT created_at
            FROM generated_contents
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 100
        """
        
        results = self.db.execute_query(query, [user_id])
        
        if not results:
            return {}
        
        time_slots = {'morning': 0, 'afternoon': 0, 'evening': 0}
        
        for row in results:
            created_at = row['created_at']
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at)
            
            hour = created_at.hour
            if 6 <= hour < 12:
                time_slots['morning'] += 1
            elif 12 <= hour < 18:
                time_slots['afternoon'] += 1
            else:
                time_slots['evening'] += 1
        
        total = sum(time_slots.values())
        if total > 0:
            return {k: round(v / total, 2) for k, v in time_slots.items()}
        
        return {}
    
    async def _calculate_user_statistics(
        self,
        user_id: int
    ) -> Dict[str, Any]:
        """
        计算用户统计数据
        """
        query = """
            SELECT 
                COUNT(*) as total_contents,
                COUNT(CASE WHEN status = 'published' THEN 1 END) as total_published,
                COUNT(DISTINCT DATE(created_at)) as active_days
            FROM generated_contents
            WHERE user_id = ?
        """
        
        result = self.db.execute_query(query, [user_id])
        
        if result:
            stats = result[0]
            
            # 计算平均质量
            quality_query = """
                SELECT AVG(cs.quality_score) as avg_quality
                FROM content_statistics cs
                JOIN generated_contents gc ON cs.content_id = gc.id
                WHERE gc.user_id = ?
            """
            
            quality_result = self.db.execute_query(quality_query, [user_id])
            avg_quality = quality_result[0]['avg_quality'] if quality_result else 0.0
            
            return {
                'total_contents': stats['total_contents'],
                'total_published': stats['total_published'],
                'active_days': stats['active_days'],
                'avg_quality': round(avg_quality or 0.0, 2)
            }
        
        return {
            'total_contents': 0,
            'total_published': 0,
            'active_days': 0,
            'avg_quality': 0.0
        }
    
    async def _get_similar_users(
        self,
        user_id: int,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取相似用户
        基于内容类型和平台偏好
        """
        # 获取当前用户的画像
        profile = await self.get_user_profile(user_id)
        
        # 简化版：基于相同的内容类型偏好
        query = """
            SELECT DISTINCT user_id
            FROM user_profiles
            WHERE user_id != ?
            AND total_contents >= 3
            LIMIT ?
        """
        
        results = self.db.execute_query(query, [user_id, limit])
        
        return results if results else []
    
    async def _get_user_keywords(self, user_id: int) -> List[str]:
        """
        获取用户历史内容的关键词
        """
        # 简化版：从用户的内容标题中提取
        query = """
            SELECT title
            FROM generated_contents
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 20
        """
        
        results = self.db.execute_query(query, [user_id])
        
        if not results:
            return []
        
        # 简单的关键词提取（实际应该使用NLP）
        keywords = set()
        for row in results:
            title = row['title']
            if title:
                # 简单分词（实际应该使用jieba等）
                words = title.split()
                keywords.update(words)
        
        return list(keywords)
    
    async def _log_recommendations(
        self,
        user_id: int,
        recommendations: List[Dict[str, Any]]
    ) -> None:
        """
        记录推荐日志
        """
        for i, rec in enumerate(recommendations):
            query = """
                INSERT INTO recommendation_logs (
                    user_id, topic_id, topic_title, recommendation_type,
                    score, position, reason, recommended_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.db.execute_update(query, [
                user_id,
                rec.get('id'),
                rec.get('title'),
                rec.get('reason', {}).get('type', 'unknown'),
                rec.get('score', 0),
                i + 1,
                json.dumps(rec.get('reason', {})),
                datetime.now().isoformat()
            ])
    
    async def record_feedback(
        self,
        recommendation_id: int,
        action: str,
        feedback: Optional[str] = None,
        comment: Optional[str] = None
    ) -> None:
        """
        记录用户反馈
        
        Args:
            recommendation_id: 推荐记录ID
            action: 操作类型 (click, use, dismiss)
            feedback: 反馈 (like, dislike, neutral)
            comment: 反馈评论
        """
        updates = []
        params = []
        
        if action == 'click':
            updates.append("is_clicked = 1")
            updates.append("clicked_at = ?")
            params.append(datetime.now().isoformat())
        elif action == 'use':
            updates.append("is_used = 1")
            updates.append("used_at = ?")
            params.append(datetime.now().isoformat())
        elif action == 'dismiss':
            updates.append("is_dismissed = 1")
        
        if feedback:
            updates.append("feedback = ?")
            params.append(feedback)
            updates.append("feedback_at = ?")
            params.append(datetime.now().isoformat())
        
        if comment:
            updates.append("feedback_comment = ?")
            params.append(comment)
        
        if updates:
            query = f"""
                UPDATE recommendation_logs
                SET {', '.join(updates)}
                WHERE id = ?
            """
            params.append(recommendation_id)
            
            self.db.execute_update(query, params)
    
    async def record_topic_usage(
        self,
        user_id: int,
        topic_id: int,
        content_id: Optional[int] = None,
        usage_type: str = 'direct',
        success: bool = True
    ) -> None:
        """
        记录话题使用
        """
        query = """
            INSERT INTO topic_usage_logs (
                user_id, topic_id, content_id, usage_type, success, used_at
            ) VALUES (?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute_update(query, [
            user_id, topic_id, content_id, usage_type,
            1 if success else 0, datetime.now().isoformat()
        ])
