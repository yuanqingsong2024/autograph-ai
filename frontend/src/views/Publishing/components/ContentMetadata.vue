<template>
  <div class="content-metadata">
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-width="80px"
      label-position="top"
    >
      <!-- 标题 -->
      <el-form-item label="标题" prop="title">
        <el-input
          v-model="formData.title"
          placeholder="请输入内容标题"
          maxlength="100"
          show-word-limit
          @input="handleTitleInput"
        />
      </el-form-item>

      <!-- 摘要 -->
      <el-form-item label="摘要" prop="summary">
        <el-input
          v-model="formData.summary"
          type="textarea"
          :rows="3"
          placeholder="请输入内容摘要"
          maxlength="200"
          show-word-limit
          @input="handleSummaryInput"
        />
      </el-form-item>

      <!-- 标签 -->
      <el-form-item label="标签" prop="tags">
        <el-select
          v-model="formData.tags"
          multiple
          filterable
          allow-create
          default-first-option
          placeholder="请选择或输入标签"
          style="width: 100%"
          @change="handleTagsChange"
        >
          <el-option
            v-for="tag in suggestedTags"
            :key="tag"
            :label="tag"
            :value="tag"
          />
        </el-select>
      </el-form-item>

      <!-- 分类 -->
      <el-form-item label="分类" prop="category">
        <el-select
          v-model="formData.category"
          placeholder="请选择分类"
          style="width: 100%"
          @change="handleCategoryChange"
        >
          <el-option
            v-for="category in categories"
            :key="category.value"
            :label="category.label"
            :value="category.value"
          />
        </el-select>
      </el-form-item>

      <!-- 封面图 -->
      <el-form-item label="封面图" prop="coverImage">
        <div class="cover-upload">
          <el-upload
            class="cover-uploader"
            :action="uploadUrl"
            :show-file-list="false"
            :before-upload="beforeCoverUpload"
            :on-success="handleCoverSuccess"
            :on-error="handleCoverError"
          >
            <img
              v-if="formData.coverImage"
              :src="formData.coverImage"
              class="cover-image"
            />
            <el-icon v-else class="cover-uploader-icon"><Plus /></el-icon>
          </el-upload>
          <div v-if="formData.coverImage" class="cover-actions">
            <el-button size="small" @click="handlePreviewCover">预览</el-button>
            <el-button size="small" type="danger" @click="handleRemoveCover"
              >删除</el-button
            >
          </div>
        </div>
      </el-form-item>

      <!-- 发布时间 -->
      <el-form-item label="发布时间" prop="publishTime">
        <el-radio-group
          v-model="publishTimeType"
          @change="handlePublishTimeTypeChange"
        >
          <el-radio label="now">立即发布</el-radio>
          <el-radio label="schedule">定时发布</el-radio>
        </el-radio-group>
        <el-date-picker
          v-if="publishTimeType === 'schedule'"
          v-model="formData.publishTime"
          type="datetime"
          placeholder="选择发布时间"
          :disabled-date="disabledDate"
          style="width: 100%; margin-top: 8px"
          @change="handlePublishTimeChange"
        />
      </el-form-item>

      <!-- 可见性 -->
      <el-form-item label="可见性" prop="visibility">
        <el-radio-group
          v-model="formData.visibility"
          @change="handleVisibilityChange"
        >
          <el-radio label="public">公开</el-radio>
          <el-radio label="private">私密</el-radio>
          <el-radio label="friends">仅好友</el-radio>
        </el-radio-group>
      </el-form-item>

      <!-- 评论设置 -->
      <el-form-item label="评论设置">
        <el-switch
          v-model="formData.allowComments"
          active-text="允许评论"
          inactive-text="关闭评论"
          @change="handleCommentsChange"
        />
      </el-form-item>

      <!-- 原创声明 -->
      <el-form-item label="原创声明">
        <el-switch
          v-model="formData.isOriginal"
          active-text="原创内容"
          inactive-text="转载内容"
          @change="handleOriginalChange"
        />
        <el-input
          v-if="!formData.isOriginal"
          v-model="formData.sourceUrl"
          placeholder="请输入原文链接"
          style="margin-top: 8px"
          @input="handleSourceUrlInput"
        />
      </el-form-item>
    </el-form>

    <!-- 图片预览对话框 -->
    <el-dialog v-model="showPreview" title="封面预览" width="60%">
      <div class="preview-container">
        <img :src="formData.coverImage" alt="封面预览" class="preview-image" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from "vue";
import { ElMessage } from "element-plus";
import { Plus } from "@element-plus/icons-vue";

const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({}),
  },
  uploadUrl: {
    type: String,
    default: "/api/upload",
  },
  suggestedTags: {
    type: Array,
    default: () => ["科技", "生活", "美食", "旅游", "娱乐", "教育"],
  },
  categories: {
    type: Array,
    default: () => [
      { label: "科技", value: "tech" },
      { label: "生活", value: "life" },
      { label: "美食", value: "food" },
      { label: "旅游", value: "travel" },
      { label: "娱乐", value: "entertainment" },
      { label: "教育", value: "education" },
    ],
  },
});

const emit = defineEmits(["update:modelValue", "change"]);

const formRef = ref();
const publishTimeType = ref("now");
const showPreview = ref(false);

const formData = reactive({
  title: "",
  summary: "",
  tags: [],
  category: "",
  coverImage: "",
  publishTime: null,
  visibility: "public",
  allowComments: true,
  isOriginal: true,
  sourceUrl: "",
  ...props.modelValue,
});

// 表单验证规则
const rules = {
  title: [
    { required: true, message: "请输入标题", trigger: "blur" },
    {
      min: 2,
      max: 100,
      message: "标题长度在 2 到 100 个字符",
      trigger: "blur",
    },
  ],
  summary: [
    { max: 200, message: "摘要长度不能超过 200 个字符", trigger: "blur" },
  ],
  category: [{ required: true, message: "请选择分类", trigger: "change" }],
};

// 监听表单数据变化
watch(
  formData,
  (newValue) => {
    emit("update:modelValue", { ...newValue });
    emit("change", { ...newValue });
  },
  { deep: true },
);

// 方法
const handleTitleInput = () => {
  // 可以添加标题输入的额外逻辑
};

const handleSummaryInput = () => {
  // 可以添加摘要输入的额外逻辑
};

const handleTagsChange = () => {
  // 限制标签数量
  if (formData.tags.length > 5) {
    formData.tags = formData.tags.slice(0, 5);
    ElMessage.warning("最多只能添加5个标签");
  }
};

const handleCategoryChange = () => {
  // 分类变化时的逻辑
};

const beforeCoverUpload = (file) => {
  const isImage = file.type.startsWith("image/");
  const isLt2M = file.size / 1024 / 1024 < 2;

  if (!isImage) {
    ElMessage.error("只能上传图片文件!");
    return false;
  }
  if (!isLt2M) {
    ElMessage.error("图片大小不能超过 2MB!");
    return false;
  }
  return true;
};

const handleCoverSuccess = (response, file) => {
  formData.coverImage = URL.createObjectURL(file.raw);
  ElMessage.success("封面上传成功");
};

const handleCoverError = () => {
  ElMessage.error("封面上传失败");
};

const handlePreviewCover = () => {
  showPreview.value = true;
};

const handleRemoveCover = () => {
  formData.coverImage = "";
  ElMessage.success("封面已删除");
};

const handlePublishTimeTypeChange = () => {
  if (publishTimeType.value === "now") {
    formData.publishTime = null;
  }
};

const handlePublishTimeChange = () => {
  // 发布时间变化时的逻辑
};

const handleVisibilityChange = () => {
  // 可见性变化时的逻辑
};

const handleCommentsChange = () => {
  // 评论设置变化时的逻辑
};

const handleOriginalChange = () => {
  if (formData.isOriginal) {
    formData.sourceUrl = "";
  }
};

const handleSourceUrlInput = () => {
  // 来源链接输入的逻辑
};

const disabledDate = (time) => {
  // 不能选择过去的日期
  return time.getTime() < Date.now() - 8.64e7;
};

// 暴露验证方法
const validate = async () => {
  try {
    await formRef.value.validate();
    return true;
  } catch (error) {
    return false;
  }
};

defineExpose({
  validate,
});
</script>

<style scoped>
.content-metadata {
  width: 100%;
}

.cover-upload {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.cover-uploader {
  width: 178px;
  height: 178px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  overflow: hidden;
  transition: all 0.3s;
}

.cover-uploader:hover {
  border-color: var(--el-color-primary);
}

.cover-uploader-icon {
  font-size: 28px;
  color: var(--el-text-color-secondary);
  width: 178px;
  height: 178px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.cover-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-actions {
  display: flex;
  gap: 8px;
}

.preview-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
}

.preview-image {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

/* 深色模式适配 */
.dark .cover-uploader {
  border-color: var(--el-border-color);
  background: var(--el-fill-color-light);
}

.dark .cover-uploader:hover {
  border-color: var(--el-color-primary);
}
</style>
