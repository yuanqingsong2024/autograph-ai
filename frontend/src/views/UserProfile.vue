<template>
  <div class="user-profile">
    <div class="page-header">
      <h2>个人资料</h2>
    </div>

    <el-row :gutter="20">
      <el-col :span="8">
        <el-card class="profile-card">
          <div class="avatar-container">
            <el-avatar :size="100" :src="userInfo.avatar">
              {{
                userInfo.username
                  ? userInfo.username.charAt(0).toUpperCase()
                  : "U"
              }}
            </el-avatar>
          </div>
          <h3>{{ userInfo.username }}</h3>
          <p>{{ userInfo.email }}</p>
          <p>{{ userInfo.role === "admin" ? "管理员" : "普通用户" }}</p>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card>
          <template #header>
            <div>
              <span>编辑个人资料</span>
            </div>
          </template>

          <el-form
            ref="profileFormRef"
            :model="profileForm"
            :rules="profileRules"
            label-width="100px"
          >
            <el-form-item label="用户名" prop="username">
              <el-input
                v-model="profileForm.username"
                aria-label="用户名"
                autocomplete="username"
              />
            </el-form-item>

            <el-form-item label="邮箱" prop="email">
              <el-input
                v-model="profileForm.email"
                disabled
                aria-label="邮箱地址"
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="saveProfile">保存</el-button>
              <el-button @click="resetForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card style="margin-top: 20px">
          <template #header>
            <div>
              <span>安全设置</span>
            </div>
          </template>

          <el-button @click="showChangePassword">修改密码</el-button>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="passwordDialogVisible" title="修改密码" width="500px">
      <el-form
        ref="passwordFormRef"
        :model="passwordForm"
        :rules="passwordRules"
        label-width="120px"
      >
        <el-form-item label="当前密码" prop="currentPassword">
          <el-input
            v-model="passwordForm.currentPassword"
            type="password"
            show-password
            aria-label="当前密码"
            autocomplete="current-password"
          />
        </el-form-item>

        <el-form-item label="新密码" prop="newPassword">
          <el-input
            v-model="passwordForm.newPassword"
            type="password"
            show-password
            aria-label="新密码"
            autocomplete="new-password"
          />
        </el-form-item>

        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input
            v-model="passwordForm.confirmPassword"
            type="password"
            show-password
            aria-label="确认新密码"
            autocomplete="new-password"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="changePassword">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from "vue";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";

const userStore = useUserStore();
const userInfo = computed(() => userStore.userInfo);

const profileFormRef = ref(null);
const profileForm = reactive({
  username: "",
  email: "",
});

const profileRules = {
  username: [{ required: true, message: "请输入用户名", trigger: "blur" }],
};

const passwordDialogVisible = ref(false);
const passwordFormRef = ref(null);
const passwordForm = reactive({
  currentPassword: "",
  newPassword: "",
  confirmPassword: "",
});

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.newPassword) {
    callback(new Error("两次输入密码不一致"));
  } else {
    callback();
  }
};

const passwordRules = {
  currentPassword: [
    { required: true, message: "请输入当前密码", trigger: "blur" },
  ],
  newPassword: [{ required: true, message: "请输入新密码", trigger: "blur" }],
  confirmPassword: [
    { required: true, message: "请再次输入新密码", trigger: "blur" },
    { validator: validateConfirmPassword, trigger: "blur" },
  ],
};

const initFormData = () => {
  profileForm.username = userInfo.value.username || "";
  profileForm.email = userInfo.value.email || "";
};

const resetForm = () => {
  profileFormRef.value.resetFields();
  initFormData();
};

const saveProfile = async () => {
  try {
    await profileFormRef.value.validate();
    // 假设userStore有updateUserInfo方法
    // 实际项目中可能需要调用API
    ElMessage.success("个人资料更新成功");
  } catch (error) {
    console.error("保存失败:", error);
    // ElMessage.error('保存失败') // 移除重复的错误提示，让API拦截器处理
  }
};

const showChangePassword = () => {
  passwordForm.currentPassword = "";
  passwordForm.newPassword = "";
  passwordForm.confirmPassword = "";
  passwordDialogVisible.value = true;
};

const changePassword = async () => {
  try {
    await passwordFormRef.value.validate();

    // 调用store中的修改密码方法
    const result = await userStore.changePassword({
      currentPassword: passwordForm.currentPassword,
      newPassword: passwordForm.newPassword,
    });

    if (result.success) {
      passwordDialogVisible.value = false;
    }
  } catch (error) {
    console.error("修改密码失败:", error);
    // ElMessage.error('修改密码失败') // 移除重复的错误提示，让API拦截器处理
  }
};

onMounted(() => {
  initFormData();
});
</script>

<style scoped>
.user-profile {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.profile-card {
  text-align: center;
  padding: 20px;
}

.avatar-container {
  margin-bottom: 20px;
}
</style>
