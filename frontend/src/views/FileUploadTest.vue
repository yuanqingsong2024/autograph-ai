<template>
  <div class="file-upload-test">
    <div class="page-header">
      <h2>MinIO文件存储测试</h2>
      <p>测试MinIO文件存储功能</p>
    </div>

    <!-- 单文件上传 -->
    <el-card class="upload-card" shadow="hover">
      <template #header>
        <span>单文件上传</span>
      </template>

      <el-upload
        class="upload-demo"
        drag
        :auto-upload="false"
        :on-change="handleFileChange"
        :file-list="fileList"
        multiple
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">支持jpg/png/gif/pdf/txt等格式文件</div>
        </template>
      </el-upload>

      <div v-if="fileList.length > 0" class="upload-actions">
        <el-input
          v-model="uploadFolder"
          placeholder="可选：指定上传文件夹"
          style="width: 200px; margin-right: 10px"
        />
        <el-button type="primary" :loading="uploading" @click="uploadFiles">
          <el-icon><Upload /></el-icon>
          上传文件
        </el-button>
        <el-button @click="clearFiles">清空</el-button>
      </div>

      <!-- 上传进度 -->
      <div v-if="uploading" class="upload-progress">
        <el-progress :percentage="uploadProgress" :status="uploadStatus" />
        <p>{{ uploadProgressText }}</p>
      </div>
    </el-card>

    <!-- 文件列表 -->
    <el-card class="file-list-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>文件列表</span>
          <el-button :loading="loading" @click="refreshFileList">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="uploadedFiles">
        <el-table-column prop="filename" label="文件名" />
        <el-table-column prop="size" label="文件大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column prop="content_type" label="文件类型" width="150" />
        <el-table-column prop="upload_time" label="上传时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.upload_time) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="downloadFile(row)">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
            <el-button size="small" type="danger" @click="deleteFile(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 测试结果 -->
    <el-card
      v-if="testResults.length > 0"
      class="test-results-card"
      shadow="hover"
    >
      <template #header>
        <span>测试结果</span>
      </template>

      <div class="test-results">
        <div
          v-for="(result, index) in testResults"
          :key="index"
          class="test-result-item"
        >
          <el-tag :type="result.success ? 'success' : 'danger'">
            {{ result.success ? "成功" : "失败" }}
          </el-tag>
          <span class="result-text">{{ result.message }}</span>
          <span class="result-time">{{ formatDate(result.time) }}</span>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  UploadFilled,
  Upload,
  Refresh,
  Download,
  Delete,
} from "@element-plus/icons-vue";
import {
  uploadFile,
  uploadMultipleFiles,
  getFileList,
  downloadFile as apiDownloadFile,
  deleteFile as apiDeleteFile,
} from "@/api";
import { formatDate } from "@/utils";

// 响应式数据
const fileList = ref([]);
const uploadFolder = ref("");
const uploading = ref(false);
const uploadProgress = ref(0);
const uploadStatus = ref("");
const uploadProgressText = ref("");
const loading = ref(false);
const uploadedFiles = ref([]);
const testResults = ref([]);

// 处理文件选择
const handleFileChange = (file, files) => {
  fileList.value = files;
};

// 清空文件列表
const clearFiles = () => {
  fileList.value = [];
};

// 上传文件
const uploadFiles = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning("请先选择文件");
    return;
  }

  uploading.value = true;
  uploadProgress.value = 0;
  uploadStatus.value = "";
  uploadProgressText.value = "准备上传...";

  try {
    const files = fileList.value.map((item) => item.raw);

    if (files.length === 1) {
      // 单文件上传
      uploadProgressText.value = "正在上传文件...";
      const result = await uploadFile(
        files[0],
        uploadFolder.value || null,
        (progress) => {
          uploadProgress.value = Math.round(
            (progress.loaded / progress.total) * 100,
          );
          uploadProgressText.value = `上传进度: ${uploadProgress.value}%`;
        },
      );

      addTestResult(true, `单文件上传成功: ${result.data.filename}`);
      ElMessage.success("文件上传成功");
    } else {
      // 多文件上传
      uploadProgressText.value = "正在批量上传文件...";
      const result = await uploadMultipleFiles(
        files,
        uploadFolder.value || null,
        (progress) => {
          uploadProgress.value = Math.round(
            (progress.loaded / progress.total) * 100,
          );
          uploadProgressText.value = `批量上传进度: ${uploadProgress.value}%`;
        },
      );

      addTestResult(true, `批量上传成功: ${result.data.length} 个文件`);
      ElMessage.success(`成功上传 ${result.data.length} 个文件`);
    }

    // 清空文件列表并刷新
    clearFiles();
    await refreshFileList();
  } catch (error) {
    console.error("上传失败:", error);
    addTestResult(false, `上传失败: ${error.message}`);
    ElMessage.error("上传失败: " + (error.message || "未知错误"));
    uploadStatus.value = "exception";
  } finally {
    uploading.value = false;
  }
};

// 刷新文件列表
const refreshFileList = async () => {
  loading.value = true;
  try {
    const result = await getFileList();
    uploadedFiles.value = result.data.files || [];
    addTestResult(
      true,
      `获取文件列表成功: ${uploadedFiles.value.length} 个文件`,
    );
  } catch (error) {
    console.error("获取文件列表失败:", error);
    addTestResult(false, `获取文件列表失败: ${error.message}`);
    ElMessage.error("获取文件列表失败: " + (error.message || "未知错误"));
  } finally {
    loading.value = false;
  }
};

// 下载文件
const downloadFile = async (file) => {
  try {
    await apiDownloadFile(file.filename);
    addTestResult(true, `下载文件成功: ${file.filename}`);
    ElMessage.success("文件下载成功");
  } catch (error) {
    console.error("下载失败:", error);
    addTestResult(false, `下载文件失败: ${error.message}`);
    ElMessage.error("下载失败: " + (error.message || "未知错误"));
  }
};

// 删除文件
const deleteFile = async (file) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除文件 "${file.filename}" 吗？`,
      "确认删除",
      {
        type: "warning",
      },
    );

    await apiDeleteFile(file.filename);
    addTestResult(true, `删除文件成功: ${file.filename}`);
    ElMessage.success("文件删除成功");
    await refreshFileList();
  } catch (error) {
    if (error === "cancel") return;
    console.error("删除失败:", error);
    addTestResult(false, `删除文件失败: ${error.message}`);
    ElMessage.error("删除失败: " + (error.message || "未知错误"));
  }
};

// 添加测试结果
const addTestResult = (success, message) => {
  testResults.value.unshift({
    success,
    message,
    time: new Date().toISOString(),
  });

  // 只保留最近20条记录
  if (testResults.value.length > 20) {
    testResults.value = testResults.value.slice(0, 20);
  }
};

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
};

// 组件挂载时获取文件列表
onMounted(() => {
  refreshFileList();
});
</script>

<style scoped>
.file-upload-test {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 5px 0;
  color: #303133;
}

.page-header p {
  margin: 0;
  color: #606266;
}

.upload-card,
.file-list-card,
.test-results-card {
  margin-bottom: 20px;
}

.upload-demo {
  margin-bottom: 20px;
}

.upload-actions {
  display: flex;
  align-items: center;
  margin-top: 20px;
}

.upload-progress {
  margin-top: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
}

.upload-progress p {
  margin: 10px 0 0 0;
  color: #606266;
  font-size: 14px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.test-results {
  max-height: 300px;
  overflow-y: auto;
}

.test-result-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid #ebeef5;
}

.test-result-item:last-child {
  border-bottom: none;
}

.result-text {
  flex: 1;
  color: #606266;
}

.result-time {
  color: #909399;
  font-size: 12px;
}
</style>
