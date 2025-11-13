# API 路径测试脚本
# 用于验证 API 路径配置是否正确

Write-Host "=== API 路径测试 ===" -ForegroundColor Cyan
Write-Host ""

# 测试推荐系统 API
Write-Host "1. 测试推荐分类 API..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8888/api/recommendations/categories" -Method GET -ErrorAction Stop
    Write-Host "   ✓ 成功: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "   ✗ 失败: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 测试 AI 模型 API
Write-Host "2. 测试 AI 模型列表 API..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8888/api/ai/models" -Method GET -ErrorAction Stop
    Write-Host "   ✓ 成功: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "   ✗ 失败: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 测试系统健康检查
Write-Host "3. 测试系统健康检查..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8888/api/health" -Method GET -ErrorAction Stop
    Write-Host "   ✓ 成功: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "   响应: $($response.Content)" -ForegroundColor Gray
} catch {
    Write-Host "   ✗ 失败: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 测试配置 API
Write-Host "4. 测试配置健康检查..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8888/api/configs/health" -Method GET -ErrorAction Stop
    Write-Host "   ✓ 成功: $($response.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "   ✗ 失败: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== 测试完成 ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "提示：" -ForegroundColor Yellow
Write-Host "- 如果看到 404 错误，说明路径配置有问题" -ForegroundColor Gray
Write-Host "- 如果看到连接错误，请确认后端服务是否在运行" -ForegroundColor Gray
Write-Host "- 请访问 http://localhost:8888/docs 查看所有可用的 API 端点" -ForegroundColor Gray
