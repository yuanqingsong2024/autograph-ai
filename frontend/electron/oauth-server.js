const express = require('express')
const { EventEmitter } = require('events')
const path = require('path')

/**
 * OAuth本地服务器
 * 用于处理桌面应用的OAuth回调
 */
class OAuthServer extends EventEmitter {
  constructor() {
    super()
    this.app = express()
    this.server = null
    this.port = null
    this.setupRoutes()
  }

  setupRoutes() {
    // 设置静态文件服务
    this.app.use(express.static(path.join(__dirname, 'oauth-pages')))

    // GitHub OAuth回调
    this.app.get('/oauth/callback/github', (req, res) => {
      const { code, state, error, error_description } = req.query
      
      if (error) {
        console.error('GitHub OAuth Error:', error, error_description)
        res.send(this.getErrorPage('GitHub', error_description || error))
        this.emit('oauth-error', { 
          provider: 'github', 
          error, 
          error_description 
        })
      } else if (code) {
        console.log('GitHub OAuth Success, code received')
        res.send(this.getSuccessPage('GitHub'))
        this.emit('oauth-success', { 
          provider: 'github', 
          code, 
          state 
        })
      } else {
        res.send(this.getErrorPage('GitHub', '未收到授权码'))
        this.emit('oauth-error', { 
          provider: 'github', 
          error: 'no_code', 
          error_description: '未收到授权码' 
        })
      }
      
      // 延迟关闭服务器，给页面时间显示
      setTimeout(() => this.stop(), 2000)
    })

    // Google OAuth回调
    this.app.get('/oauth/callback/google', (req, res) => {
      const { code, state, error, error_description } = req.query
      
      if (error) {
        console.error('Google OAuth Error:', error, error_description)
        res.send(this.getErrorPage('Google', error_description || error))
        this.emit('oauth-error', { 
          provider: 'google', 
          error, 
          error_description 
        })
      } else if (code) {
        console.log('Google OAuth Success, code received')
        res.send(this.getSuccessPage('Google'))
        this.emit('oauth-success', { 
          provider: 'google', 
          code, 
          state 
        })
      } else {
        res.send(this.getErrorPage('Google', '未收到授权码'))
        this.emit('oauth-error', { 
          provider: 'google', 
          error: 'no_code', 
          error_description: '未收到授权码' 
        })
      }
      
      // 延迟关闭服务器，给页面时间显示
      setTimeout(() => this.stop(), 2000)
    })

    // 健康检查端点
    this.app.get('/health', (req, res) => {
      res.json({ status: 'ok', timestamp: new Date().toISOString() })
    })
  }

  /**
   * 启动OAuth服务器
   * @returns {Promise<number>} 返回服务器端口号
   */
  start() {
    return new Promise((resolve, reject) => {
      // 使用固定端口3000，避免redirect_uri_mismatch错误
      const OAUTH_PORT = 3000
      this.server = this.app.listen(OAUTH_PORT, 'localhost', (err) => {
        if (err) {
          reject(err)
          return
        }
        
        this.port = this.server.address().port
        console.log(`OAuth callback server started on port ${this.port}`)
        resolve(this.port)
      })
      
      this.server.on('error', (err) => {
        console.error('OAuth server error:', err)
        this.emit('error', err)
      })
    })
  }

  /**
   * 停止OAuth服务器
   */
  stop() {
    if (this.server) {
      console.log('Stopping OAuth callback server')
      this.server.close(() => {
        console.log('OAuth callback server stopped')
      })
      this.server = null
      this.port = null
    }
  }

  /**
   * 获取回调URL
   * @param {string} provider OAuth提供商 (github/google)
   * @returns {string} 回调URL
   */
  getCallbackUrl(provider) {
    if (!this.port) {
      throw new Error('OAuth server not started')
    }
    return `http://localhost:${this.port}/oauth/callback/${provider}`
  }

  /**
   * 生成成功页面HTML
   * @param {string} provider OAuth提供商名称
   * @returns {string} HTML内容
   */
  getSuccessPage(provider) {
    return `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>登录成功</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            backdrop-filter: blur(10px);
        }
        .icon {
            font-size: 4rem;
            margin-bottom: 1rem;
        }
        h1 {
            margin: 0 0 1rem 0;
            font-size: 2rem;
        }
        p {
            margin: 0;
            opacity: 0.8;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">✅</div>
        <h1>${provider} 登录成功</h1>
        <p>正在跳转到应用...</p>
        <p style="margin-top: 1rem; font-size: 0.9rem;">您可以关闭此页面</p>
    </div>
    <script>
        // 2秒后自动关闭窗口
        setTimeout(() => {
            window.close();
        }, 2000);
    </script>
</body>
</html>`
  }

  /**
   * 生成错误页面HTML
   * @param {string} provider OAuth提供商名称
   * @param {string} error 错误信息
   * @returns {string} HTML内容
   */
  getErrorPage(provider, error) {
    return `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>登录失败</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
            color: white;
        }
        .container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            backdrop-filter: blur(10px);
            max-width: 400px;
        }
        .icon {
            font-size: 4rem;
            margin-bottom: 1rem;
        }
        h1 {
            margin: 0 0 1rem 0;
            font-size: 2rem;
        }
        .error {
            background: rgba(255, 255, 255, 0.2);
            padding: 1rem;
            border-radius: 5px;
            margin: 1rem 0;
            font-family: monospace;
            font-size: 0.9rem;
        }
        p {
            margin: 0;
            opacity: 0.8;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">❌</div>
        <h1>${provider} 登录失败</h1>
        <div class="error">${error}</div>
        <p>请关闭此页面并重试</p>
    </div>
    <script>
        // 5秒后自动关闭窗口
        setTimeout(() => {
            window.close();
        }, 5000);
    </script>
</body>
</html>`
  }
}

module.exports = OAuthServer