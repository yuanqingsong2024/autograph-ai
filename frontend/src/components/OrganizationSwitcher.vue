<template>
  <el-dropdown @command="handleCommand" trigger="click" class="org-switcher">
    <div class="org-switcher-trigger">
      <el-icon class="org-icon"><OfficeBuilding /></el-icon>
      <span class="org-name">{{ currentOrg?.name || '选择工作空间' }}</span>
      <el-tag v-if="currentOrg" size="small" :type="getPlanType(currentOrg.plan)">
        {{ getPlanName(currentOrg.plan) }}
      </el-tag>
      <el-icon class="arrow-icon"><ArrowDown /></el-icon>
    </div>
    <template #dropdown>
      <el-dropdown-menu class="org-dropdown-menu">
        <!-- 当前组织 -->
        <div class="dropdown-header">工作空间</div>
        
        <!-- 组织列表 -->
        <el-dropdown-item
          v-for="org in userOrgs"
          :key="org.id"
          :command="org.id"
          :class="{ active: org.id === currentOrg?.id }"
        >
          <div class="org-item">
            <el-icon v-if="org.id === currentOrg?.id" class="check-icon"><Check /></el-icon>
            <span class="org-item-name">{{ org.name }}</span>
            <el-tag size="small" :type="getPlanType(org.plan)" class="org-plan-tag">
              {{ getPlanName(org.plan) }}
            </el-tag>
          </div>
        </el-dropdown-item>

        <el-dropdown-divider />

        <!-- 操作 -->
        <el-dropdown-item command="create" divided>
          <el-icon><Plus /></el-icon>
          创建新组织
        </el-dropdown-item>
        
        <el-dropdown-item command="settings">
          <el-icon><Setting /></el-icon>
          组织设置
        </el-dropdown-item>

        <el-dropdown-item command="invite">
          <el-icon><Plus /></el-icon>
          邀请成员
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>

  <!-- 创建组织对话框 -->
  <el-dialog
    v-model="showCreateDialog"
    title="创建新组织"
    width="500px"
    :close-on-click-modal="false"
  >
    <el-form
      ref="createFormRef"
      :model="createForm"
      :rules="createRules"
      label-width="100px"
    >
      <el-form-item label="组织名称" prop="name">
        <el-input
          v-model="createForm.name"
          placeholder="请输入组织名称"
          maxlength="50"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="组织描述">
        <el-input
          v-model="createForm.description"
          type="textarea"
          :rows="3"
          placeholder="请输入组织描述（可选）"
          maxlength="200"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="套餐计划">
        <el-radio-group v-model="createForm.plan">
          <el-radio label="free">免费版</el-radio>
          <el-radio label="pro">专业版</el-radio>
          <el-radio label="agency">代理版</el-radio>
          <el-radio label="enterprise">企业版</el-radio>
        </el-radio-group>
      </el-form-item>

      <el-alert
        v-if="createForm.plan !== 'free'"
        type="info"
        :closable="false"
        show-icon
      >
        <template #title>
          创建后需配置支付方式才能激活 {{ getPlanName(createForm.plan) }}
        </template>
      </el-alert>
    </el-form>

    <template #footer>
      <el-button @click="showCreateDialog = false">取消</el-button>
      <el-button type="primary" :loading="isCreating" @click="handleCreate">
        创建
      </el-button>
    </template>
  </el-dialog>

  <!-- 邀请成员对话框 -->
  <el-dialog
    v-model="showInviteDialog"
    title="邀请成员"
    width="500px"
    :close-on-click-modal="false"
  >
    <el-form
      ref="inviteFormRef"
      :model="inviteForm"
      :rules="inviteRules"
      label-width="100px"
    >
      <el-form-item label="邮箱地址" prop="email">
        <el-input
          v-model="inviteForm.email"
          placeholder="请输入被邀请人邮箱"
        />
      </el-form-item>

      <el-form-item label="角色" prop="role">
        <el-select v-model="inviteForm.role" placeholder="选择角色">
          <el-option label="管理员" value="admin" />
          <el-option label="成员" value="member" />
          <el-option label="查看者" value="viewer" />
        </el-select>
      </el-form-item>

      <el-form-item label="附加消息">
        <el-input
          v-model="inviteForm.message"
          type="textarea"
          :rows="2"
          placeholder="添加一条消息（可选）"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="showInviteDialog = false">取消</el-button>
      <el-button type="primary" :loading="isInviting" @click="handleInvite">
        发送邀请
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
/**
 * 组织切换器组件
 * 
 * 提供组织选择、创建、设置和成员邀请功能
 */
import { ref, computed } from 'vue'
import {
  ElDropdown,
  ElDropdownMenu,
  ElDropdownItem,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElButton,
  ElIcon,
  ElTag,
  ElRadio,
  ElRadioGroup,
  ElSelect,
  ElOption,
  ElAlert,
  ElMessage,
  ElDivider,
  type FormInstance,
  type FormRules
} from 'element-plus'
import {
  OfficeBuilding,
  ArrowDown,
  Check,
  Plus,
  Setting,
  User
} from '@element-plus/icons-vue'

// 类型定义
interface Organization {
  id: string
  name: string
  plan: 'free' | 'pro' | 'agency' | 'enterprise'
  description?: string
  memberCount?: number
}

interface User {
  id: string
  name: string
  email: string
}

// Props
interface Props {
  currentOrg?: Organization | null
  userOrgs?: Organization[]
  user?: User | null
}

const props = withDefaults(defineProps<Props>(), {
  currentOrg: null,
  userOrgs: () => [],
  user: null
})

// Emits
const emit = defineEmits<{
  (e: 'switch', orgId: string): void
  (e: 'create', data: { name: string; description?: string; plan: string }): void
  (e: 'settings', orgId: string): void
  (e: 'invite', data: { orgId: string; email: string; role: string; message?: string }): void
}>()

// 状态
const showCreateDialog = ref(false)
const showInviteDialog = ref(false)
const isCreating = ref(false)
const isInviting = ref(false)

// 创建表单
const createFormRef = ref<FormInstance>()
const createForm = ref({
  name: '',
  description: '',
  plan: 'free'
})

const createRules: FormRules = {
  name: [
    { required: true, message: '请输入组织名称', trigger: 'blur' },
    { min: 2, max: 50, message: '名称长度在 2-50 个字符', trigger: 'blur' }
  ]
}

// 邀请表单
const inviteFormRef = ref<FormInstance>()
const inviteForm = ref({
  email: '',
  role: 'member',
  message: ''
})

const inviteRules: FormRules = {
  email: [
    { required: true, message: '请输入邮箱地址', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择角色', trigger: 'change' }
  ]
}

// 套餐名称
const getPlanName = (plan: string): string => {
  const names: Record<string, string> = {
    free: '免费版',
    pro: '专业版',
    agency: '代理版',
    enterprise: '企业版'
  }
  return names[plan] || plan
}

// 套餐标签类型
const getPlanType = (plan: string): 'primary' | 'success' | 'warning' | 'danger' | 'info' => {
  const types: Record<string, 'primary' | 'success' | 'warning' | 'danger' | 'info'> = {
    free: 'info',
    pro: 'success',
    agency: 'warning',
    enterprise: 'danger'
  }
  return types[plan] || ''
}

// 处理命令
function handleCommand(command: string) {
  switch (command) {
    case 'create':
      showCreateDialog.value = true
      break
    case 'settings':
      if (props.currentOrg) {
        emit('settings', props.currentOrg.id)
      }
      break
    case 'invite':
      showInviteDialog.value = true
      break
    default:
      // 切换组织
      emit('switch', command)
  }
}

// 创建组织
async function handleCreate() {
  if (!createFormRef.value) return

  try {
    await createFormRef.value.validate()
    isCreating.value = true

    emit('create', {
      name: createForm.value.name,
      description: createForm.value.description || undefined,
      plan: createForm.value.plan
    })

    ElMessage.success('组织创建成功')
    showCreateDialog.value = false
    
    // 重置表单
    createForm.value = {
      name: '',
      description: '',
      plan: 'free'
    }
  } catch {
    // 验证失败
  } finally {
    isCreating.value = false
  }
}

// 邀请成员
async function handleInvite() {
  if (!inviteFormRef.value || !props.currentOrg) return

  try {
    await inviteFormRef.value.validate()
    isInviting.value = true

    emit('invite', {
      orgId: props.currentOrg.id,
      email: inviteForm.value.email,
      role: inviteForm.value.role,
      message: inviteForm.value.message || undefined
    })

    ElMessage.success('邀请已发送')
    showInviteDialog.value = false
    
    // 重置表单
    inviteForm.value = {
      email: '',
      role: 'member',
      message: ''
    }
  } catch {
    // 验证失败
  } finally {
    isInviting.value = false
  }
}
</script>

<style scoped>
.org-switcher {
  display: inline-block;
}

.org-switcher-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.org-switcher-trigger:hover {
  background: #e4e7ed;
}

.org-icon {
  font-size: 18px;
  color: #6366f1;
}

.org-name {
  font-weight: 500;
  color: #303133;
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrow-icon {
  font-size: 14px;
  color: #909399;
}

:deep(.org-dropdown-menu) {
  min-width: 280px;
}

.dropdown-header {
  padding: 12px 16px;
  font-size: 12px;
  color: #909399;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.org-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.check-icon {
  color: #67c23a;
}

.org-item-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.org-plan-tag {
  flex-shrink: 0;
}

:deep(.el-dropdown-menu__item.active) {
  background: #f5f7fa;
  color: #606266;
}
</style>
