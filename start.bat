@echo off
chcp 65001 >nul
echo ========================================
echo    Autograph.ai 启动脚本
echo ========================================
echo.

:: 检查 Python 是否安装
echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    py --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo ❌ 错误: 未找到 Python 安装
        echo 请先安装 Python 3.9+ 并添加到 PATH
        echo 安装指南: 查看 INSTALL.md 文件
        pause
        exit /b 1
    ) else (
        set PYTHON_CMD=py
    )
) else (
    set PYTHON_CMD=python
)
echo ✅ Python 环境检查通过

:: 检查依赖包
echo [2/4] 检查依赖包...
%PYTHON_CMD% -c "import streamlit" >nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  检测到缺少依赖包，正在安装...
    %PYTHON_CMD% -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo ❌ 依赖包安装失败
        echo 请手动运行: %PYTHON_CMD% -m pip install -r requirements.txt
        pause
        exit /b 1
    )
else (
    echo ✅ 依赖包检查通过
)

:: 初始化项目
echo [3/4] 初始化项目...
if not exist "data" (
    echo 🔧 首次运行，正在初始化项目...
    %PYTHON_CMD% setup.py
    if %errorlevel% neq 0 (
        echo ❌ 项目初始化失败
        pause
        exit /b 1
    )
    echo ✅ 项目初始化完成
) else (
    echo ✅ 项目已初始化
)

:: 启动应用
echo [4/4] 启动 Autograph.ai...
echo.
echo 🚀 正在启动应用，请稍候...
echo 📱 应用将在浏览器中自动打开
echo 🌐 默认地址: http://localhost:8501
echo.
echo 💡 提示: 首次使用请先在"系统配置"页面配置 API 密钥
echo ⏹️  按 Ctrl+C 可停止应用
echo.

%PYTHON_CMD% -m streamlit run app.py

if %errorlevel% neq 0 (
    echo.
    echo ❌ 应用启动失败
    echo 请检查错误信息或查看 INSTALL.md 获取帮助
    pause
)

echo.
echo 👋 感谢使用 Autograph.ai!
pause