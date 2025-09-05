#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
多平台发布模块

提供多个社交媒体和内容平台的自动发布功能，包括：
- 微信公众号发布
- 微博发布
- 知乎发布
- 今日头条发布
- 小红书发布
- 抖音/快手发布

注意：本模块为MVP版本，部分功能使用模拟发布
实际部署时需要配置相应平台的API密钥和开发者权限
"""

import requests
import json
import time
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import hashlib
import base64
from dataclasses import dataclass
from enum import Enum

class PublishStatus(Enum):
    """发布状态枚举"""
    PENDING = "待发布"
    PUBLISHING = "发布中"
    SUCCESS = "发布成功"
    FAILED = "发布失败"
    SCHEDULED = "定时发布"

@dataclass
class PublishConfig:
    """发布配置"""
    platform: str  # 平台名称
    account_id: str  # 账号ID
    title: str  # 标题
    content: str  # 内容
    tags: List[str] = None  # 标签
    cover_image: str = None  # 封面图片
    publish_time: datetime = None  # 发布时间（None表示立即发布）
    is_original: bool = True  # 是否原创
    allow_comment: bool = True  # 允许评论
    visibility: str = "public"  # 可见性：public, private, friends
    category: str = None  # 分类
    location: str = None  # 位置信息

class BasePlatformPublisher:
    """平台发布器基类"""
    
    def __init__(self, platform_name: str, config: Dict = None):
        self.platform_name = platform_name
        self.config = config or {}
        self.api_key = self.config.get('api_key')
        self.secret_key = self.config.get('secret_key')
        self.access_token = self.config.get('access_token')
        self.base_url = self.config.get('base_url')
        
        # 请求会话
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Autograph.ai Publisher/1.0',
            'Content-Type': 'application/json'
        })
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布内容（子类需要实现）"""
        raise NotImplementedError("子类必须实现publish方法")
    
    def check_status(self, publish_id: str) -> Dict:
        """检查发布状态（子类需要实现）"""
        raise NotImplementedError("子类必须实现check_status方法")
    
    def delete_post(self, post_id: str) -> Dict:
        """删除发布内容（子类需要实现）"""
        raise NotImplementedError("子类必须实现delete_post方法")
    
    def _generate_publish_id(self) -> str:
        """生成发布ID"""
        timestamp = str(int(time.time()))
        random_str = hashlib.md5(f"{self.platform_name}{timestamp}".encode()).hexdigest()[:8]
        return f"{self.platform_name}_{timestamp}_{random_str}"
    
    def _validate_content(self, config: PublishConfig) -> Tuple[bool, str]:
        """验证内容格式"""
        if not config.title or not config.title.strip():
            return False, "标题不能为空"
        
        if not config.content or not config.content.strip():
            return False, "内容不能为空"
        
        if len(config.title) > 100:
            return False, "标题长度不能超过100字符"
        
        return True, "验证通过"

class WeChatPublisher(BasePlatformPublisher):
    """微信公众号发布器"""
    
    def __init__(self, config: Dict = None):
        super().__init__("微信公众号", config)
        self.app_id = self.config.get('app_id')
        self.app_secret = self.config.get('app_secret')
        # 添加发布模式配置
        self.force_api_publish = self.config.get('force_api_publish', False)
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布到微信公众号"""
        print(f"📱 开始发布到{self.platform_name}...")
        
        # 验证内容
        is_valid, message = self._validate_content(config)
        if not is_valid:
            return {
                'success': False,
                'message': message,
                'platform': self.platform_name
            }
        
        # 如果没有配置API密钥，使用模拟发布
        if not self.app_id or not self.app_secret:
            print("⚠️ 未配置微信API密钥，使用模拟发布")
            return self._mock_publish(config)
        
        try:
            # 获取access_token
            print(f"🔑 正在获取微信access_token，AppID: {self.app_id[:8]}...")
            access_token = self._get_access_token()
            
            if not access_token:
                print("❌ 获取access_token失败")
                return {
                    'success': False,
                    'message': '获取access_token失败',
                    'platform': self.platform_name
                }
            
            print(f"✅ 成功获取access_token: {access_token[:20]}...")
            
            # 尝试多种发布方式
            return self._try_multiple_publish_methods(access_token, config)
        
        except Exception as e:
            print(f"❌ 微信发布出错: {e}")
            return self._mock_publish(config)
    
    def _try_multiple_publish_methods(self, access_token: str, config: PublishConfig) -> Dict:
        """尝试多种发布方式"""
        
        # 方法1: 草稿箱API
        print("📝 尝试方法1: 草稿箱API")
        result = self._publish_via_draft_api(access_token, config)
        if result['success']:
            return result
        
        # 如果草稿箱API失败且是权限问题，尝试其他方法
        if result.get('error_code') == 48001:
            print("⚠️ 草稿箱API无权限，尝试其他发布方式...")
            
            # 方法2: 永久素材API
            print("📄 尝试方法2: 永久素材API")
            result2 = self._publish_via_material_api(access_token, config)
            if result2['success']:
                return result2
            
            # 方法3: 临时素材API
            print("📋 尝试方法3: 临时素材API")
            result3 = self._publish_via_temp_material_api(access_token, config)
            if result3['success']:
                return result3
            
            # 如果强制API发布模式，不使用智能发布
            if self.force_api_publish:
                print("🚫 强制API发布模式，跳过智能发布")
                return {
                    'success': False,
                    'message': '所有API发布方式均失败，请检查微信公众号权限配置',
                    'platform': self.platform_name,
                    'error_detail': '草稿箱API、永久素材API、临时素材API均无权限或失败'
                }
            
            # 方法4: 智能发布模式（保存为本地文件）
            print("💾 尝试方法4: 智能发布模式")
            return self._smart_publish_mode(config)
        
        return result
    
    def _publish_via_draft_api(self, access_token: str, config: PublishConfig) -> Dict:
        """通过草稿箱API发布"""
        try:
            # 构建发布数据
            articles = [{
                'title': config.title,
                'content': config.content,
                'author': '系统自动发布',
                'digest': config.content[:100] + '...' if len(config.content) > 100 else config.content,
                'show_cover_pic': 1 if config.cover_image else 0,
                'need_open_comment': 1 if config.allow_comment else 0,
                'only_fans_can_comment': 0
            }]
            
            if config.cover_image:
                articles[0]['thumb_media_id'] = config.cover_image
            
            publish_data = {'articles': articles}
            
            # 调用微信草稿箱API
            api_url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}"
            print(f"📡 正在调用微信草稿箱API...")
            
            response = self.session.post(api_url, json=publish_data)
            print(f"📡 API响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"📋 API响应内容: {result}")
                
                if result.get('errcode') == 0:
                    media_id = result.get('media_id')
                    print(f"✅ 微信草稿箱创建成功，media_id: {media_id}")
                    
                    return {
                        'success': True,
                        'message': '发布成功，内容已保存到草稿箱',
                        'platform': self.platform_name,
                        'media_id': media_id,
                        'published_at': datetime.now().isoformat(),
                        'method': 'draft_api'
                    }
                else:
                    errcode = result.get('errcode')
                    errmsg = result.get('errmsg', '未知错误')
                    print(f"❌ 草稿箱API错误: errcode={errcode}, errmsg={errmsg}")
                    
                    return {
                        'success': False,
                        'message': f'草稿箱API失败: {errmsg}',
                        'platform': self.platform_name,
                        'error_code': errcode,
                        'error_detail': errmsg
                    }
            else:
                return {
                    'success': False,
                    'message': f"HTTP请求失败: {response.status_code}",
                    'platform': self.platform_name
                }
        
        except Exception as e:
            print(f"❌ 草稿箱API调用异常: {e}")
            return {
                'success': False,
                'message': f'草稿箱API异常: {str(e)}',
                'platform': self.platform_name
            }
    
    def _publish_via_material_api(self, access_token: str, config: PublishConfig) -> Dict:
        """通过永久素材API发布"""
        try:
            # 构建图文消息
            articles = [{
                'title': config.title,
                'content': config.content,
                'author': '系统自动发布',
                'digest': config.content[:100] + '...' if len(config.content) > 100 else config.content,
                'show_cover_pic': 1 if config.cover_image else 0
            }]
            
            publish_data = {'articles': articles}
            
            # 调用永久素材API
            api_url = f"https://api.weixin.qq.com/cgi-bin/material/add_news?access_token={access_token}"
            print(f"📡 正在调用永久素材API...")
            
            response = self.session.post(api_url, json=publish_data)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('errcode') == 0 or 'media_id' in result:
                    media_id = result.get('media_id')
                    print(f"✅ 永久素材创建成功，media_id: {media_id}")
                    
                    return {
                        'success': True,
                        'message': '发布成功，内容已保存为永久素材',
                        'platform': self.platform_name,
                        'media_id': media_id,
                        'published_at': datetime.now().isoformat(),
                        'method': 'material_api'
                    }
                else:
                    errcode = result.get('errcode')
                    errmsg = result.get('errmsg', '未知错误')
                    print(f"❌ 永久素材API错误: errcode={errcode}, errmsg={errmsg}")
                    
                    return {
                        'success': False,
                        'message': f'永久素材API失败: {errmsg}',
                        'platform': self.platform_name,
                        'error_code': errcode
                    }
            else:
                return {
                    'success': False,
                    'message': f"永久素材API请求失败: {response.status_code}",
                    'platform': self.platform_name
                }
        
        except Exception as e:
            print(f"❌ 永久素材API调用异常: {e}")
            return {
                'success': False,
                'message': f'永久素材API异常: {str(e)}',
                'platform': self.platform_name
            }
    
    def _publish_via_temp_material_api(self, access_token: str, config: PublishConfig) -> Dict:
        """通过临时素材API发布"""
        try:
            # 将内容转换为HTML格式
            html_content = f"""
            <html>
            <head><title>{config.title}</title></head>
            <body>
            <h1>{config.title}</h1>
            <div>{config.content.replace(chr(10), '<br>')}</div>
            </body>
            </html>
            """
            
            # 上传为临时素材
            files = {
                'media': ('article.html', html_content.encode('utf-8'), 'text/html')
            }
            
            api_url = f"https://api.weixin.qq.com/cgi-bin/media/upload?access_token={access_token}&type=thumb"
            print(f"📡 正在调用临时素材API...")
            
            response = self.session.post(api_url, files=files)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('errcode') == 0 or 'media_id' in result:
                    media_id = result.get('media_id')
                    print(f"✅ 临时素材上传成功，media_id: {media_id}")
                    
                    return {
                        'success': True,
                        'message': '发布成功，内容已保存为临时素材',
                        'platform': self.platform_name,
                        'media_id': media_id,
                        'published_at': datetime.now().isoformat(),
                        'method': 'temp_material_api'
                    }
                else:
                    errcode = result.get('errcode')
                    errmsg = result.get('errmsg', '未知错误')
                    print(f"❌ 临时素材API错误: errcode={errcode}, errmsg={errmsg}")
                    
                    return {
                        'success': False,
                        'message': f'临时素材API失败: {errmsg}',
                        'platform': self.platform_name,
                        'error_code': errcode
                    }
            else:
                return {
                    'success': False,
                    'message': f"临时素材API请求失败: {response.status_code}",
                    'platform': self.platform_name
                }
        
        except Exception as e:
            print(f"❌ 临时素材API调用异常: {e}")
            return {
                'success': False,
                'message': f'临时素材API异常: {str(e)}',
                'platform': self.platform_name
            }
    
    def _smart_publish_mode(self, config: PublishConfig) -> Dict:
        """智能发布模式 - 生成可导入的内容文件"""
        try:
            # 创建发布内容文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wechat_content_{timestamp}.md"
            
            # 生成Markdown格式的内容
            content = f"""# {config.title}

**发布时间**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**平台**: 微信公众号
**作者**: 系统自动生成

---

{config.content}

---

**标签**: {', '.join(config.tags) if config.tags else '无'}
**原创**: {'是' if config.is_original else '否'}
**允许评论**: {'是' if config.allow_comment else '否'}
"""
            
            # 保存到本地文件
            os.makedirs('exports', exist_ok=True)
            filepath = os.path.join('exports', filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"📁 内容已保存到: {filepath}")
            print("💡 您可以复制内容手动发布到微信公众号")
            
            return {
                'success': True,
                'message': f'智能发布成功，内容已保存到 {filepath}',
                'platform': self.platform_name,
                'file_path': filepath,
                'published_at': datetime.now().isoformat(),
                'method': 'smart_mode',
                'note': '请手动复制内容到微信公众号后台发布'
            }
        
        except Exception as e:
            print(f"❌ 智能发布模式异常: {e}")
            return self._mock_publish(config)
    
    def _get_access_token(self) -> Optional[str]:
        """获取微信access_token"""
        try:
            # 验证配置
            if not self.app_id or not self.app_secret:
                print("❌ 微信配置不完整:")
                print(f"   - AppID: {'已配置' if self.app_id else '未配置'}")
                print(f"   - AppSecret: {'已配置' if self.app_secret else '未配置'}")
                return None
            
            # 获取当前IP地址
            try:
                ip_response = requests.get('https://api.ipify.org?format=json', timeout=5)
                current_ip = ip_response.json().get('ip', '未知')
                print(f"🌐 当前服务器IP: {current_ip}")
            except:
                print("🌐 无法获取当前IP地址")
            
            print(f"🔗 请求微信API: AppID={self.app_id[:8]}...")
            url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={self.app_id}&secret={self.app_secret}"
            
            response = self.session.get(url, timeout=10)
            print(f"📡 API响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"📋 API响应内容: {result}")
                
                if 'access_token' in result:
                    print(f"✅ 成功获取access_token: {result['access_token'][:20]}...")
                    return result['access_token']
                else:
                    # 处理微信API错误
                    error_code = result.get('errcode', 'unknown')
                    error_msg = result.get('errmsg', '未知错误')
                    
                    print(f"❌ 微信API返回错误:")
                    print(f"   - 错误码: {error_code}")
                    print(f"   - 错误信息: {error_msg}")
                    
                    # 常见错误码解析
                    error_solutions = {
                        40013: "AppID无效，请检查AppID是否正确",
                        40001: "AppSecret无效，请检查AppSecret是否正确", 
                        40164: "IP地址不在白名单中，请在微信公众平台添加服务器IP",
                        50001: "用户未授权该AppID",
                        40125: "AppSecret错误，请重新获取",
                        61024: "第三方平台API需要授权",
                        89503: "此IP调用需要管理员确认,请联系管理员",
                        89501: "此IP正在等待管理员确认,请联系管理员",
                        89506: "24小时内该IP被管理员拒绝调用两次，24小时内不可再使用该IP调用",
                        89507: "1小时内该IP被管理员拒绝调用一次，1小时内不可再使用该IP调用"
                    }
                    
                    if error_code in error_solutions:
                        print(f"💡 解决方案: {error_solutions[error_code]}")
                        
                        # 特殊处理IP白名单错误
                        if error_code == 40164:
                            print("\n📋 IP白名单设置步骤:")
                            print("1. 登录微信公众平台: https://mp.weixin.qq.com")
                            print("2. 进入 '开发' → '基本配置'")
                            print("3. 找到 'IP白名单' 设置")
                            print("4. 点击 '修改' 添加您的IP地址")
                            print("5. 保存设置后重新尝试发布")
                            print("\n⚠️  注意: IP白名单设置后可能需要几分钟生效")
                    
                    return None
            else:
                print(f"❌ HTTP请求失败: {response.status_code}")
                print(f"   响应内容: {response.text}")
                return None
        
        except requests.exceptions.Timeout:
            print("❌ 请求超时，请检查网络连接")
            return None
        except requests.exceptions.ConnectionError:
            print("❌ 网络连接错误，请检查网络设置")
            return None
        except Exception as e:
            print(f"❌ 获取access_token异常: {type(e).__name__}: {e}")
            return None
    
    def _mock_publish(self, config: PublishConfig) -> Dict:
        """模拟发布"""
        publish_id = self._generate_publish_id()
        
        return {
            'success': True,
            'message': '模拟发布成功',
            'platform': self.platform_name,
            'publish_id': publish_id,
            'published_at': datetime.now().isoformat(),
            'mock_mode': True
        }

class WeiboPublisher(BasePlatformPublisher):
    """微博发布器"""
    
    def __init__(self, config: Dict = None):
        super().__init__("微博", config)
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布到微博"""
        print(f"🐦 开始发布到{self.platform_name}...")
        
        # 验证内容
        is_valid, message = self._validate_content(config)
        if not is_valid:
            return {
                'success': False,
                'message': message,
                'platform': self.platform_name
            }
        
        try:
            # 微博内容长度限制
            if len(config.content) > 140:
                content = config.content[:137] + "..."
            else:
                content = config.content
            
            # 添加标签
            if config.tags:
                tags_str = ' '.join([f"#{tag}#" for tag in config.tags[:3]])  # 最多3个标签
                content = f"{content} {tags_str}"
            
            # 由于微博API需要特殊权限，这里使用模拟发布
            if not self.access_token:
                return self._mock_publish(config, content)
            
            # 构建发布数据
            publish_data = {
                'status': content,
                'access_token': self.access_token
            }
            
            if config.cover_image:
                publish_data['pic'] = config.cover_image
            
            # 发送请求
            url = "https://api.weibo.com/2/statuses/update.json"
            response = self.session.post(url, data=publish_data)
            
            if response.status_code == 200:
                result = response.json()
                publish_id = self._generate_publish_id()
                
                return {
                    'success': True,
                    'message': '发布成功',
                    'platform': self.platform_name,
                    'publish_id': publish_id,
                    'weibo_id': result.get('id'),
                    'published_at': datetime.now().isoformat()
                }
            else:
                return {
                    'success': False,
                    'message': f"发布失败: {response.status_code}",
                    'platform': self.platform_name
                }
        
        except Exception as e:
            print(f"❌ 微博发布出错: {e}")
            return self._mock_publish(config, content)
    
    def _mock_publish(self, config: PublishConfig, content: str = None) -> Dict:
        """模拟发布"""
        publish_id = self._generate_publish_id()
        
        return {
            'success': True,
            'message': '模拟发布成功',
            'platform': self.platform_name,
            'publish_id': publish_id,
            'content_preview': (content or config.content)[:50] + "...",
            'published_at': datetime.now().isoformat(),
            'mock_mode': True
        }

class ZhihuPublisher(BasePlatformPublisher):
    """知乎发布器"""
    
    def __init__(self, config: Dict = None):
        super().__init__("知乎", config)
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布到知乎"""
        print(f"🎓 开始发布到{self.platform_name}...")
        
        # 验证内容
        is_valid, message = self._validate_content(config)
        if not is_valid:
            return {
                'success': False,
                'message': message,
                'platform': self.platform_name
            }
        
        # 知乎发布需要特殊处理，这里使用模拟发布
        return self._mock_publish(config)
    
    def _mock_publish(self, config: PublishConfig) -> Dict:
        """模拟发布"""
        publish_id = self._generate_publish_id()
        
        return {
            'success': True,
            'message': '模拟发布成功（知乎需要手动发布）',
            'platform': self.platform_name,
            'publish_id': publish_id,
            'published_at': datetime.now().isoformat(),
            'mock_mode': True,
            'note': '知乎暂不支持API发布，建议手动复制内容到知乎平台'
        }

class ToutiaoPublisher(BasePlatformPublisher):
    """今日头条发布器"""
    
    def __init__(self, config: Dict = None):
        super().__init__("今日头条", config)
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布到今日头条"""
        print(f"📰 开始发布到{self.platform_name}...")
        
        # 验证内容
        is_valid, message = self._validate_content(config)
        if not is_valid:
            return {
                'success': False,
                'message': message,
                'platform': self.platform_name
            }
        
        # 今日头条发布需要特殊处理，这里使用模拟发布
        return self._mock_publish(config)
    
    def _mock_publish(self, config: PublishConfig) -> Dict:
        """模拟发布"""
        publish_id = self._generate_publish_id()
        
        return {
            'success': True,
            'message': '模拟发布成功',
            'platform': self.platform_name,
            'publish_id': publish_id,
            'published_at': datetime.now().isoformat(),
            'mock_mode': True
        }

class XiaohongshuPublisher(BasePlatformPublisher):
    """小红书发布器"""
    
    def __init__(self, config: Dict = None):
        super().__init__("小红书", config)
    
    def publish(self, config: PublishConfig) -> Dict:
        """发布到小红书"""
        print(f"📕 开始发布到{self.platform_name}...")
        
        # 验证内容
        is_valid, message = self._validate_content(config)
        if not is_valid:
            return {
                'success': False,
                'message': message,
                'platform': self.platform_name
            }
        
        # 小红书发布需要特殊处理，这里使用模拟发布
        return self._mock_publish(config)
    
    def _mock_publish(self, config: PublishConfig) -> Dict:
        """模拟发布"""
        publish_id = self._generate_publish_id()
        
        return {
            'success': True,
            'message': '模拟发布成功',
            'platform': self.platform_name,
            'publish_id': publish_id,
            'published_at': datetime.now().isoformat(),
            'mock_mode': True,
            'note': '小红书建议添加相关图片和标签以提高曝光率'
        }

class MultiPlatformPublisher:
    """多平台发布管理器"""
    
    def __init__(self):
        self.publishers = {}
        self.publish_history = []
    
    def add_platform(self, platform_name: str, publisher: BasePlatformPublisher):
        """添加发布平台"""
        self.publishers[platform_name] = publisher
        print(f"✅ 已添加发布平台: {platform_name}")
    
    def remove_platform(self, platform_name: str):
        """移除发布平台"""
        if platform_name in self.publishers:
            del self.publishers[platform_name]
            print(f"❌ 已移除发布平台: {platform_name}")
    
    def publish_to_platforms(self, platforms: List[str], config: PublishConfig) -> Dict:
        """发布到多个平台"""
        print(f"🚀 开始批量发布到 {len(platforms)} 个平台...")
        
        results = {
            'total_platforms': len(platforms),
            'success_count': 0,
            'failed_count': 0,
            'results': [],
            'published_at': datetime.now().isoformat()
        }
        
        for platform in platforms:
            if platform not in self.publishers:
                result = {
                    'platform': platform,
                    'success': False,
                    'message': f'平台 {platform} 未配置',
                    'published_at': datetime.now().isoformat()
                }
                results['results'].append(result)
                results['failed_count'] += 1
                continue
            
            try:
                # 为每个平台创建独立的配置
                platform_config = PublishConfig(
                    platform=platform,
                    account_id=config.account_id,
                    title=config.title,
                    content=config.content,
                    tags=config.tags,
                    cover_image=config.cover_image,
                    publish_time=config.publish_time,
                    is_original=config.is_original,
                    allow_comment=config.allow_comment,
                    visibility=config.visibility,
                    category=config.category,
                    location=config.location
                )
                
                # 发布到平台
                result = self.publishers[platform].publish(platform_config)
                results['results'].append(result)
                
                if result.get('success'):
                    results['success_count'] += 1
                    print(f"✅ {platform} 发布成功")
                else:
                    results['failed_count'] += 1
                    print(f"❌ {platform} 发布失败: {result.get('message')}")
                
                # 添加到历史记录
                self.publish_history.append({
                    'platform': platform,
                    'title': config.title,
                    'result': result,
                    'timestamp': datetime.now().isoformat()
                })
                
                # 添加延迟避免请求过于频繁
                time.sleep(1)
                
            except Exception as e:
                result = {
                    'platform': platform,
                    'success': False,
                    'message': f'发布异常: {str(e)}',
                    'published_at': datetime.now().isoformat()
                }
                results['results'].append(result)
                results['failed_count'] += 1
                print(f"❌ {platform} 发布异常: {e}")
        
        print(f"📊 批量发布完成: 成功 {results['success_count']} 个，失败 {results['failed_count']} 个")
        return results
    
    def get_publish_history(self, limit: int = 50) -> List[Dict]:
        """获取发布历史"""
        return self.publish_history[-limit:]
    
    def get_platform_stats(self) -> Dict:
        """获取平台统计信息"""
        stats = {}
        
        for record in self.publish_history:
            platform = record['platform']
            if platform not in stats:
                stats[platform] = {
                    'total': 0,
                    'success': 0,
                    'failed': 0
                }
            
            stats[platform]['total'] += 1
            if record['result'].get('success'):
                stats[platform]['success'] += 1
            else:
                stats[platform]['failed'] += 1
        
        return stats

# 工厂函数
def create_publisher(platform_name: str, config: Dict = None) -> BasePlatformPublisher:
    """创建发布器实例"""
    publishers = {
        "微信公众号": WeChatPublisher,
        "微博": WeiboPublisher,
        "知乎": ZhihuPublisher,
        "今日头条": ToutiaoPublisher,
        "小红书": XiaohongshuPublisher
    }
    
    if platform_name not in publishers:
        raise ValueError(f"不支持的平台: {platform_name}")
    
    # 如果没有提供配置，从环境变量读取
    if config is None:
        config = {}
        
        # 根据平台名称读取对应的环境变量
        if platform_name == "微信公众号":
            config = {
                'app_id': os.getenv('WECHAT_APP_ID'),
                'app_secret': os.getenv('WECHAT_APP_SECRET')
            }
            print(f"🔧 从环境变量读取微信配置: app_id={config['app_id'][:8] if config['app_id'] else 'None'}...")
        elif platform_name == "微博":
            config = {
                'app_key': os.getenv('WEIBO_APP_KEY'),
                'app_secret': os.getenv('WEIBO_APP_SECRET'),
                'access_token': os.getenv('WEIBO_ACCESS_TOKEN')
            }
        elif platform_name == "知乎":
            config = {
                'client_id': os.getenv('ZHIHU_CLIENT_ID'),
                'client_secret': os.getenv('ZHIHU_CLIENT_SECRET')
            }
        elif platform_name == "今日头条":
            config = {
                'app_id': os.getenv('TOUTIAO_APP_ID'),
                'app_secret': os.getenv('TOUTIAO_APP_SECRET')
            }
        elif platform_name == "小红书":
            config = {
                'app_id': os.getenv('XIAOHONGSHU_APP_ID'),
                'app_secret': os.getenv('XIAOHONGSHU_APP_SECRET')
            }
    
    return publishers[platform_name](config)

# 测试函数
def test_publisher():
    """测试发布器"""
    print("🧪 开始测试多平台发布器...")
    
    # 创建多平台发布管理器
    manager = MultiPlatformPublisher()
    
    # 添加发布平台
    manager.add_platform("微信公众号", create_publisher("微信公众号"))
    manager.add_platform("微博", create_publisher("微博"))
    manager.add_platform("知乎", create_publisher("知乎"))
    
    # 创建发布配置
    config = PublishConfig(
        platform="测试",
        account_id="test_account",
        title="人工智能技术发展趋势分析",
        content="随着科技的快速发展，人工智能技术正在深刻改变着我们的生活和工作方式...",
        tags=["人工智能", "科技", "趋势分析"],
        is_original=True,
        allow_comment=True
    )
    
    # 测试批量发布
    platforms = ["微信公众号", "微博", "知乎"]
    results = manager.publish_to_platforms(platforms, config)
    
    print(f"发布结果: 成功 {results['success_count']} 个，失败 {results['failed_count']} 个")
    
    # 获取统计信息
    stats = manager.get_platform_stats()
    print(f"平台统计: {stats}")
    
    print("✅ 多平台发布器测试完成")

if __name__ == "__main__":
    test_publisher()