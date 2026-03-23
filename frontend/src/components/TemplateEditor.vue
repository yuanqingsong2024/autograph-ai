<template>
  <div class="template-editor">
    <el-form
      ref="formRef"
      :model="formData"
      :rules="formRules"
      label-width="120px"
    >
      <el-form-item label="模板名称" prop="name">
        <el-input
          v-model="formData.name"
          placeholder="请输入模板名称"
          maxlength="200"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="模板描述" prop="description">
        <el-input
          v-model="formData.description"
          type="textarea"
          :rows="3"
          placeholder="请输入模板描述"
        />
      </el-form-item>

      <el-row :gutter="16">
        <el-col :span="12">
          <el-form-item label="分类" prop="category_id">
            <el-select
              v-model="formData.category_id"
              placeholder="请选择分类"
              style="width: 100%"
            >
              <el-option
                v-for="category in categories"
                :key="category.id"
                :label="category.name"
                :value="category.id"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="内容类型" prop="content_type">
            <el-input
              v-model="formData.content_type"
              placeholder="如：营销、教程、新闻"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="标签">
        <el-tag
          v-for="tag in formData.tags"
          :key="tag"
          closable
          style="margin-right: 8px"
          @close="removeTag(tag)"
        >
          {{ tag }}
        </el-tag>
        <el-input
          v-model="newTag"
          size="small"
          style="width: 150px"
          placeholder="添加标签"
          @keyup.enter="addTag"
        >
          <template #append>
            <el-button @click="addTag">添加</el-button>
          </template>
        </el-input>
      </el-form-item>

      <el-form-item label="目标平台">
        <el-checkbox-group v-model="formData.target_platforms">
          <el-checkbox label="weibo">微博</el-checkbox>
          <el-checkbox label="wechat">微信</el-checkbox>
          <el-checkbox label="xiaohongshu">小红书</el-checkbox>
          <el-checkbox label="douyin">抖音</el-checkbox>
          <el-checkbox label="zhihu">知乎</el-checkbox>
          <el-checkbox label="bilibili">B站</el-checkbox>
        </el-checkbox-group>
      </el-form-item>

      <el-divider content-position="left">模板内容</el-divider>

      <el-form-item label="标题模板" prop="title_template">
        <el-input
          v-model="formData.title_template"
          type="textarea"
          :rows="2"
          placeholder="使用 {{变量名}} 表示变量，如：{{product_name}} 正式发布"
        />
        <span class="form-hint"> 提示：使用 {{ 变量名 }} 来插入变量 </span>
      </el-form-item>

      <el-form-item label="内容模板" prop="content_template">
        <el-input
          v-model="formData.content_template"
          type="textarea"
          :rows="10"
          placeholder="输入内容模板..."
        />
        <div class="template-toolbar">
          <el-button size="small" @click="insertVariable"> 插入变量 </el-button>
          <el-button size="small" @click="insertLoop"> 插入循环 </el-button>
          <el-button size="small" @click="extractVariables">
            提取变量
          </el-button>
        </div>
      </el-form-item>

      <el-form-item label="摘要模板">
        <el-input
          v-model="formData.summary_template"
          type="textarea"
          :rows="3"
          placeholder="可选：输入摘要模板"
        />
      </el-form-item>

      <el-divider content-position="left">变量定义</el-divider>

      <el-form-item label="变量列表">
        <div class="variables-list">
          <el-card
            v-for="(variable, index) in formData.variables"
            :key="index"
            class="variable-card"
            shadow="hover"
          >
            <div class="variable-header">
              <span class="variable-index">{{ index + 1 }}</span>
              <el-button
                type="danger"
                size="small"
                text
                @click="removeVariable(index)"
              >
                删除
              </el-button>
            </div>
            <el-row :gutter="12">
              <el-col :span="8">
                <el-input
                  v-model="variable.name"
                  placeholder="变量名（英文）"
                  size="small"
                />
              </el-col>
              <el-col :span="8">
                <el-input
                  v-model="variable.label"
                  placeholder="显示名称"
                  size="small"
                />
              </el-col>
              <el-col :span="8">
                <el-select
                  v-model="variable.type"
                  placeholder="类型"
                  size="small"
                  style="width: 100%"
                >
                  <el-option label="文本" value="text" />
                  <el-option label="多行文本" value="textarea" />
                  <el-option label="数字" value="number" />
                  <el-option label="选择器" value="select" />
                  <el-option label="日期" value="date" />
                  <el-option label="URL" value="url" />
                  <el-option label="数组" value="array" />
                </el-select>
              </el-col>
            </el-row>
            <el-row :gutter="12" style="margin-top: 8px">
              <el-col :span="16">
                <el-input
                  v-model="variable.placeholder"
                  placeholder="提示文本"
                  size="small"
                />
              </el-col>
              <el-col :span="8">
                <el-checkbox v-model="variable.required" size="small">
                  必填
                </el-checkbox>
              </el-col>
            </el-row>
            <el-input
              v-if="variable.type === 'select'"
              v-model="variable.optionsText"
              placeholder="选项（用逗号分隔）"
              size="small"
              style="margin-top: 8px"
              @input="updateOptions(variable)"
            />
          </el-card>

          <el-button
            type="primary"
            plain
            style="width: 100%; margin-top: 12px"
            @click="addVariable"
          >
            <el-icon><Plus /></el-icon>
            添加变量
          </el-button>
        </div>
      </el-form-item>

      <el-form-item label="公开模板">
        <el-switch v-model="formData.is_public" />
        <span class="form-hint"> 公开后其他用户也可以使用此模板 </span>
      </el-form-item>

      <el-form-item>
        <el-button @click="handleCancel">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">
          创建模板
        </el-button>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("TemplateEditor");
import { ref, reactive, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { templateApi } from "@/api/template";

const emit = defineEmits(["success", "cancel"]);

// 状态
const formRef = ref(null);
const submitting = ref(false);
const categories = ref([]);
const newTag = ref("");

// 表单数据
const formData = reactive({
  name: "",
  description: "",
  category_id: null,
  content_type: "",
  tags: [],
  target_platforms: [],
  title_template: "",
  content_template: "",
  summary_template: "",
  variables: [],
  is_public: false,
});

// 表单验证规则
const formRules = {
  name: [{ required: true, message: "请输入模板名称", trigger: "blur" }],
  description: [{ required: true, message: "请输入模板描述", trigger: "blur" }],
  category_id: [{ required: true, message: "请选择分类", trigger: "change" }],
  title_template: [
    { required: true, message: "请输入标题模板", trigger: "blur" },
  ],
  content_template: [
    { required: true, message: "请输入内容模板", trigger: "blur" },
  ],
};

// 加载分类
const loadCategories = async () => {
  try {
    const response = await templateApi.getCategories();
    if (response.success) {
      categories.value = response.data;
    }
  } catch (error) {
    log.error("加载分类失败:", error);
  }
};

// 标签操作
const addTag = () => {
  const tag = newTag.value.trim();
  if (tag && !formData.tags.includes(tag)) {
    formData.tags.push(tag);
    newTag.value = "";
  }
};

const removeTag = (tag) => {
  const index = formData.tags.indexOf(tag);
  if (index > -1) {
    formData.tags.splice(index, 1);
  }
};

// 变量操作
const addVariable = () => {
  formData.variables.push({
    name: "",
    label: "",
    type: "text",
    placeholder: "",
    required: false,
    options: [],
    optionsText: "",
  });
};

const removeVariable = (index) => {
  formData.variables.splice(index, 1);
};

const updateOptions = (variable) => {
  if (variable.optionsText) {
    variable.options = variable.optionsText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  }
};

// 插入变量
const insertVariable = async () => {
  const { value } = await ElMessageBox.prompt("请输入变量名", "插入变量", {
    confirmButtonText: "插入",
    cancelButtonText: "取消",
    inputPattern: /^[a-zA-Z_][a-zA-Z0-9_]*$/,
    inputErrorMessage: "变量名只能包含字母、数字和下划线，且不能以数字开头",
  });

  if (value) {
    formData.content_template += `{{${value}}}`;
  }
};

// 插入循环
const insertLoop = async () => {
  const { value } = await ElMessageBox.prompt("请输入数组变量名", "插入循环", {
    confirmButtonText: "插入",
    cancelButtonText: "取消",
    inputPattern: /^[a-zA-Z_][a-zA-Z0-9_]*$/,
    inputErrorMessage: "变量名只能包含字母、数字和下划线，且不能以数字开头",
  });

  if (value) {
    formData.content_template += `\n{{#${value}}}\n• {{.}}\n{{/${value}}}\n`;
  }
};

// 提取变量
const extractVariables = async () => {
  try {
    const template = formData.title_template + "\n" + formData.content_template;
    const response = await templateApi.extractVariables(template);

    if (response.success && response.data.variables.length > 0) {
      const existingVars = formData.variables.map((v) => v.name);
      const newVars = response.data.variables.filter(
        (v) => !existingVars.includes(v),
      );

      newVars.forEach((varName) => {
        formData.variables.push({
          name: varName,
          label: varName,
          type: "text",
          placeholder: `请输入${varName}`,
          required: false,
          options: [],
          optionsText: "",
        });
      });

      ElMessage.success(`提取到 ${newVars.length} 个新变量`);
    } else {
      ElMessage.info("未发现新变量");
    }
  } catch (error) {
    ElMessage.error("提取变量失败");
    log.error("提取变量失败:", error);
  }
};

// 提交表单
const handleSubmit = async () => {
  try {
    await formRef.value?.validate();

    // 验证变量
    if (formData.variables.length === 0) {
      ElMessage.warning("请至少添加一个变量");
      return;
    }

    for (const variable of formData.variables) {
      if (!variable.name || !variable.label) {
        ElMessage.warning("请完善所有变量的名称和标签");
        return;
      }
    }

    submitting.value = true;

    // 准备提交数据
    const submitData = {
      ...formData,
      variables: formData.variables.map((v) => ({
        name: v.name,
        label: v.label,
        type: v.type,
        placeholder: v.placeholder,
        required: v.required,
        options: v.options,
      })),
    };

    const response = await templateApi.createTemplate(submitData);

    if (response.success) {
      ElMessage.success("模板创建成功");
      emit("success", response.data);
    }
  } catch (error) {
    if (error !== false) {
      ElMessage.error("创建模板失败");
      log.error("创建模板失败:", error);
    }
  } finally {
    submitting.value = false;
  }
};

// 取消
const handleCancel = () => {
  emit("cancel");
};

// 初始化
onMounted(() => {
  loadCategories();
});
</script>

<style scoped>
.template-editor {
  padding: 20px;
}

.form-hint {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
}

.template-toolbar {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.variables-list {
  width: 100%;
}

.variable-card {
  margin-bottom: 12px;
}

.variable-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.variable-index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: #409eff;
  color: white;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}
</style>
