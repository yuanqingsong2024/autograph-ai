#!/usr/bin/env python3
"""测试 Publishing API"""
import requests

base = 'http://127.0.0.1:8000'

# Login
resp = requests.post(f'{base}/api/v1/auth/login', json={'username': 'test_seo_001', 'password': 'Test@123456'})
token = resp.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}
print('登录成功')

# 1. Test GET /api/v1/publishing/publish - should 404 since router has no prefix
print('\n=== 测试发布路由 ===')
r = requests.get(f'{base}/api/v1/publishing/publish', headers=headers)
print('GET /api/v1/publishing/publish:', r.status_code, r.json())

# Check if there's a /publish endpoint directly
r = requests.get(f'{base}/publish', headers=headers)
print('GET /publish:', r.status_code, r.json()[:100] if r.text else 'empty')

# Check available routes
r = requests.get(f'{base}/openapi.json', headers=headers)
paths = r.json().get('paths', {})
print('\n=== 可用发布相关路由 ===')
for path in sorted(paths.keys()):
    if 'publish' in path.lower() or 'platform' in path.lower():
        methods = list(paths[path].keys())
        print(f'  {path}: {methods}')

# 2. Test POST /publish (without prefix)
print('\n=== 测试 POST /publish ===')
# First create some content
r = requests.post(f'{base}/api/v1/content/generate', headers=headers, json={
    'keyword': '测试关键词',
    'platform': 'wechat',
    'style': 'informative'
})
print('创建内容:', r.status_code, r.json() if r.status_code != 200 else 'OK')

# Check content list
r = requests.get(f'{base}/api/v1/content/list', headers=headers)
print('内容列表:', r.json())
