<template>
  <div ref="containerRef" class="geo-radar-3d">
    <div v-if="!isSupported" class="fallback">
      <el-alert type="warning" :closable="false">
        您的浏览器不支持 WebGL，无法显示 3D 可视化
      </el-alert>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * GEO 3D 雷达图组件
 * 
 * 使用 Three.js 渲染交互式 3D 雷达图，展示 GEO 评分的 5 个维度：
 * - Answer Block (30%)
 * - Self-Containment (25%)
 * - Structure (20%)
 * - Statistics (15%)
 * - Authority (10%)
 */
import { ref, onMounted, onUnmounted, watch, computed } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

interface GEODimensions {
  answerBlock: number      // Answer Block (30%)
  selfContainment: number  // 自包含性 (25%)
  structure: number        // 结构 (20%)
  statistics: number       // 统计 (15%)
  authority: number        // 权威性 (10%)
}

interface Props {
  dimensions: GEODimensions
  size?: number
  animated?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  size: 400,
  animated: true
})

const containerRef = ref<HTMLElement>()
const isSupported = ref(true)

// Three.js 对象
let scene: THREE.Scene
let camera: THREE.PerspectiveCamera
let renderer: THREE.WebGLRenderer
let controls: OrbitControls
let animationId: number
let radarMesh: THREE.Mesh
let lineMesh: THREE.LineSegments

// 维度标签和权重
const dimensionLabels = ['Answer Block', 'Self-Containment', 'Structure', 'Statistics', 'Authority']
const dimensionWeights = [0.30, 0.25, 0.20, 0.15, 0.10]

/**
 * 检查 WebGL 支持
 */
function checkWebGLSupport(): boolean {
  try {
    const canvas = document.createElement('canvas')
    return !!(
      window.WebGLRenderingContext &&
      (canvas.getContext('webgl') || canvas.getContext('experimental-webgl'))
    )
  } catch {
    return false
  }
}

/**
 * 初始化 Three.js 场景
 */
function initScene() {
  if (!containerRef.value) return

  const width = containerRef.value.clientWidth || props.size
  const height = containerRef.value.clientHeight || props.size

  // 场景
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0x1a1a2e)

  // 相机
  camera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000)
  camera.position.set(0, 2, 5)

  // 渲染器
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
  renderer.setSize(width, height)
  renderer.setPixelRatio(window.devicePixelRatio)
  containerRef.value.appendChild(renderer.domElement)

  // 控制器
  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.05
  controls.autoRotate = props.animated
  controls.autoRotateSpeed = 1.0

  // 灯光
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
  scene.add(ambientLight)

  const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
  directionalLight.position.set(5, 5, 5)
  scene.add(directionalLight)

  // 创建雷达图
  createRadar()

  // 开始渲染循环
  animate()
}

/**
 * 创建 3D 雷达图
 */
function createRadar() {
  const dimensionValues = [
    props.dimensions.answerBlock / 100,
    props.dimensions.selfContainment / 100,
    props.dimensions.structure / 100,
    props.dimensions.statistics / 100,
    props.dimensions.authority / 100
  ]

  // 创建多边形顶点
  const points: THREE.Vector3[] = []
  const center = new THREE.Vector3(0, 0, 0)

  for (let i = 0; i < 5; i++) {
    const angle = (i / 5) * Math.PI * 2 - Math.PI / 2
    const radius = dimensionValues[i]
    const x = Math.cos(angle) * radius
    const z = Math.sin(angle) * radius
    points.push(new THREE.Vector3(x, 0, z))
  }

  // 创建填充多边形
  const shape = new THREE.Shape()
  shape.moveTo(points[0].x, points[0].z)
  for (let i = 1; i < points.length; i++) {
    shape.lineTo(points[i].x, points[i].z)
  }
  shape.lineTo(points[0].x, points[0].z)

  const geometry = new THREE.ShapeGeometry(shape)
  const material = new THREE.MeshBasicMaterial({
    color: 0x6366f1,
    transparent: true,
    opacity: 0.6,
    side: THREE.DoubleSide
  })

  radarMesh = new THREE.Mesh(geometry, material)
  radarMesh.rotation.x = -Math.PI / 2
  radarMesh.position.y = 0.01
  scene.add(radarMesh)

  // 创建网格线
  const lineGeometry = new THREE.BufferGeometry()
  const linePositions: number[] = []

  // 连接顶点
  for (let i = 0; i < points.length; i++) {
    linePositions.push(center.x, 0, center.z)
    linePositions.push(points[i].x, 0, points[i].z)
  }

  // 连接多边形边
  for (let i = 0; i < points.length; i++) {
    const p1 = points[i]
    const p2 = points[(i + 1) % points.length]
    linePositions.push(p1.x, 0, p1.z)
    linePositions.push(p2.x, 0, p2.z)
  }

  // 创建同心多边形
  for (let r = 0.25; r <= 1; r += 0.25) {
    for (let i = 0; i < points.length; i++) {
      const angle1 = (i / 5) * Math.PI * 2 - Math.PI / 2
      const angle2 = ((i + 1) / 5) * Math.PI * 2 - Math.PI / 2
      linePositions.push(
        Math.cos(angle1) * r, 0, Math.sin(angle1) * r,
        Math.cos(angle2) * r, 0, Math.sin(angle2) * r
      )
    }
  }

  lineGeometry.setAttribute('position', new THREE.Float32BufferAttribute(linePositions, 3))

  const lineMaterial = new THREE.LineBasicMaterial({
    color: 0x818cf8,
    transparent: true,
    opacity: 0.5
  })

  lineMesh = new THREE.LineSegments(lineGeometry, lineMaterial)
  scene.add(lineMesh)

  // 创建数据点
  const dotGeometry = new THREE.SphereGeometry(0.08, 16, 16)
  const dotMaterial = new THREE.MeshBasicMaterial({ color: 0xf472b6 })

  points.forEach((point, index) => {
    const dot = new THREE.Mesh(dotGeometry, dotMaterial)
    dot.position.copy(point)
    scene.add(dot)
  })

  // 添加轴标签
  createLabels(points, dimensionValues)
}

/**
 * 创建维度标签
 */
function createLabels(points: THREE.Vector3[], labelValues: number[]) {
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')!
  canvas.width = 128
  canvas.height = 64

  points.forEach((point, index) => {
    // 绘制标签背景
    ctx.fillStyle = 'rgba(99, 102, 241, 0.8)'
    ctx.roundRect(0, 0, 128, 64, 8)
    ctx.fill()

    // 绘制文字
    ctx.fillStyle = '#ffffff'
    ctx.font = 'bold 14px sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(dimensionLabels[index], 64, 22)

    ctx.font = '12px sans-serif'
    ctx.fillStyle = '#c4b5fd'
    ctx.fillText(`${Math.round(labelValues[index] * 100)}%`, 64, 44)

    const texture = new THREE.CanvasTexture(canvas)
    const spriteMaterial = new THREE.SpriteMaterial({ map: texture })
    const sprite = new THREE.Sprite(spriteMaterial)
    
    // 定位标签
    const angle = (index / 5) * Math.PI * 2 - Math.PI / 2
    const distance = 1.3
    sprite.position.set(
      Math.cos(angle) * distance,
      0.5,
      Math.sin(angle) * distance
    )
    sprite.scale.set(0.5, 0.25, 1)
    scene.add(sprite)
  })
}

// 获取当前值用于标签
const values = computed(() => [
  props.dimensions.answerBlock,
  props.dimensions.selfContainment,
  props.dimensions.structure,
  props.dimensions.statistics,
  props.dimensions.authority
])

/**
 * 动画循环
 */
function animate() {
  animationId = requestAnimationFrame(animate)
  controls.update()
  renderer.render(scene, camera)
}

/**
 * 处理窗口大小变化
 */
function onResize() {
  if (!containerRef.value || !renderer || !camera) return

  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight

  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

/**
 * 清理资源
 */
function dispose() {
  if (animationId) {
    cancelAnimationFrame(animationId)
  }
  
  if (renderer) {
    renderer.dispose()
    renderer.domElement.remove()
  }
  
  if (controls) {
    controls.dispose()
  }
  
  scene?.traverse((object) => {
    if (object instanceof THREE.Mesh) {
      object.geometry.dispose()
      if (object.material instanceof THREE.Material) {
        object.material.dispose()
      }
    }
  })
}

// 监听维度变化，更新雷达图
watch(() => props.dimensions, () => {
  if (scene) {
    // 移除旧雷达图
    scene.remove(radarMesh)
    scene.remove(lineMesh)
    // 重建
    createRadar()
  }
}, { deep: true })

// 生命周期
onMounted(() => {
  isSupported.value = checkWebGLSupport()
  if (isSupported.value) {
    initScene()
    window.addEventListener('resize', onResize)
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  dispose()
})
</script>

<style scoped>
.geo-radar-3d {
  width: 100%;
  height: 100%;
  min-height: 400px;
  border-radius: 12px;
  overflow: hidden;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
}

.fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 20px;
}

:deep(canvas) {
  display: block;
}
</style>
