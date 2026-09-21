#!/usr/bin/env python3
"""测试 SEO keywords API"""
import requests

base = 'http://127.0.0.1:8000'

# Login
resp = requests.post(f'{base}/api/v1/auth/login', json={'username': 'test_seo_001', 'password': 'Test@123456'})
token = resp.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}
print('登录成功，token:', token[:30], '...')

# Test GET
r = requests.get(f'{base}/api/v1/seo/keywords/track', headers=headers)
print('GET /api/v1/seo/keywords/track:', r.json())

# Test POST
r = requests.post(f'{base}/api/v1/seo/keywords/track', headers=headers, params={'keyword': '测试关键词'})
print('POST /api/v1/seo/keywords/track:', r.json())

# Test GET again
r = requests.get(f'{base}/api/v1/seo/keywords/track', headers=headers)
print('GET /api/v1/seo/keywords/track (after add):', r.json())

# Test DELETE
if r.json()['data']['keywords']:
    kw_id = r.json()['data']['keywords'][0]['id']
    r = requests.delete(f'{base}/api/v1/seo/keywords/track/{kw_id}', headers=headers)
    print(f'DELETE /api/v1/seo/keywords/track/{kw_id}:', r.json())
