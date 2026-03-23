<template>
  <div class="loader-root-custom">
    <div class="loader-bg"></div>

    <div class="loader-content">
      <div class="cube-wrapper">
        <div class="cube">
          <div class="side front"></div>
          <div class="side back"></div>
          <div class="side right"></div>
          <div class="side left"></div>
          <div class="side top"></div>
          <div class="side bottom"></div>
        </div>
        <div class="shadow"></div>
      </div>

      <div class="text-content">
        <h2>系统初始化</h2>
        <div class="progress-track">
          <div class="progress-bar"></div>
        </div>
        <div class="status-msg">正在加载核心模块...</div>
      </div>
    </div>
  </div>
</template>

<script setup>
// Purely presentation
</script>

<style scoped>
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap");

.loader-root-custom {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: "Inter", sans-serif;
  z-index: 9999;
}

.loader-bg {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at center, #ffffff 0%, #e2e8f0 100%);
}

.loader-content {
  position: relative;
  text-align: center;
  z-index: 10;
}

/* 3D Cube Loader */
.cube-wrapper {
  width: 60px;
  height: 60px;
  margin: 0 auto 40px;
  perspective: 800px;
}

.cube {
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  animation: rotate 4s infinite linear;
}

.side {
  position: absolute;
  width: 60px;
  height: 60px;
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.5);
  box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
}

.front {
  transform: rotateY(0deg) translateZ(30px);
}
.back {
  transform: rotateY(180deg) translateZ(30px);
}
.right {
  transform: rotateY(90deg) translateZ(30px);
}
.left {
  transform: rotateY(-90deg) translateZ(30px);
}
.top {
  transform: rotateX(90deg) translateZ(30px);
}
.bottom {
  transform: rotateX(-90deg) translateZ(30px);
}

@keyframes rotate {
  0% {
    transform: rotateX(0deg) rotateY(0deg);
  }
  100% {
    transform: rotateX(360deg) rotateY(360deg);
  }
}

.shadow {
  width: 60px;
  height: 20px;
  background: rgba(0, 0, 0, 0.1);
  border-radius: 50%;
  margin: 20px auto 0;
  filter: blur(5px);
  animation: shadow 4s infinite linear;
}

@keyframes shadow {
  0%,
  100% {
    transform: scaleX(1);
    opacity: 0.5;
  }
  50% {
    transform: scaleX(0.8);
    opacity: 0.3;
  }
}

/* Text */
h2 {
  font-size: 20px;
  color: #1e293b;
  margin: 0 0 20px;
  font-weight: 600;
  letter-spacing: -0.5px;
}

.progress-track {
  width: 240px;
  height: 4px;
  background: #cbd5e1;
  border-radius: 2px;
  overflow: hidden;
  margin: 0 auto 10px;
}

.progress-bar {
  width: 100%;
  height: 100%;
  background: #3b82f6;
  border-radius: 2px;
  transform: translateX(-100%);
  animation: load 2s infinite ease-in-out;
}

@keyframes load {
  0% {
    transform: translateX(-100%);
  }
  50% {
    transform: translateX(0);
  }
  100% {
    transform: translateX(100%);
  }
}

.status-msg {
  font-size: 13px;
  color: #64748b;
  min-height: 20px;
}
</style>
