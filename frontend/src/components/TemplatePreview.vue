<template>
  <div class="template-preview">
    <el-row :gutter="20">
      <!-- 左侧：模板信息 -->
      <el-col :span="10">
        <div class="template-detail">
          <h3>{{ template.name }}</h3>
          <p class="description">{{ template.description }}</p>

          <div class="meta-info">
            <el-descriptions :column="1" border>
              <el-descriptions-item label="分类">
                {{ template.category_name }}
              </el-descriptions-item>
              <el-descriptions-item label="内容类型">
                {{ template.content_type || "通用" }}
              </el-descriptions-item>
              <el-descriptions-item label="目标平台">
                <el-tag
                  v-for="platform in template.target_platforms"
                  :key="platform"
                  size="small"
                  style="margin-right: 4px"
                >
                  {{ platform }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="评分">
                <el-rate
                  v-model="template.rating"
                  disabled
                  show-score
                  text-color="#ff9900"
                />
                <span
                  style="margin-left: 8px; color: var(--color-text-secondary)"
                >
                  ({{ template.rating_count }} 人评价)
                </span>
              </el-descriptions-item>
              <el-descriptions-item label="使用次数">
                {{ template.usage_count }}
              </el-descriptions-item>
            </el-descriptions>
          </div>

          <div class="tags-section">
            <h4>标签</h4>
            <el-tag
              v-for="tag in template.tags"
              :key="tag"
              style="margin-right: 8px; margin-bottom: 8px"
            >
              {{ tag }}
            </el-tag>
          </div>

          <!-- 变量输入表单 -->
          <div class="variables-section">
            <h4>填写变量</h4>
            <el-form
              ref="formRef"
              :model="variableValues"
              :rules="formRules"
              label-width="120px"
            >
              <el-form-item
                v-for="variable in template.variables"
                :key="variable.name"
                :label="variable.label"
                :prop="variable.name"
                :required="variable.required"
              >
                <!-- 文本输入 -->
                <el-input
                  v-if="variable.type === 'text'"
                  v-model="variableValues[variable.name]"
                  :placeholder="
                    variable.placeholder || `请输入${variable.label}`
                  "
                />

                <!-- 多行文本 -->
                <el-input
                  v-else-if="variable.type === 'textarea'"
                  v-model="variableValues[variable.name]"
                  type="textarea"
                  :rows="3"
                  :placeholder="
                    variable.placeholder || `请输入${variable.label}`
                  "
                />

                <!-- 数字输入 -->
                <el-input-number
                  v-else-if="variable.type === 'number'"
                  v-model="variableValues[variable.name]"
                  :placeholder="variable.placeholder"
                />

                <!-- 选择器 -->
                <el-select
                  v-else-if="variable.type === 'select'"
                  v-model="variableValues[variable.name]"
                  :placeholder="`请选择${variable.label}`"
                >
                  <el-option
                    v-for="option in variable.options"
                    :key="option"
                    :label="option"
                    :value="option"
                  />
                </el-select>

                <!-- 日期选择 -->
                <el-date-picker
                  v-else-if="variable.type === 'date'"
                  v-model="variableValues[variable.name]"
                  type="date"
                  :placeholder="`请选择${variable.label}`"
                  format="YYYY-MM-DD"
                  value-format="YYYY-MM-DD"
                />

                <!-- URL 输入 -->
                <el-input
                  v-else-if="variable.type === 'url'"
                  v-model="variableValues[variable.name]"
                  :placeholder="
                    variable.placeholder || `请输入${variable.label}`
                  "
                >
                  <template #prepend>
                    <el-icon><Link /></el-icon>
                  </template>
                </el-input>

                <!-- 数组输入 -->
                <div v-else-if="variable.type === 'array'">
                  <el-tag
                    v-for="(item, index) in variableValues[variable.name]"
                    :key="index"
                    closable
                    style="margin-right: 8px; margin-bottom: 8px"
                    @close="removeArrayItem(variable.name, index)"
                  >
                    {{ item }}
                  </el-tag>
                  <el-input
                    v-model="arrayInputs[variable.name]"
                    size="small"
                    style="width: 200px"
                    :placeholder="`添加${variable.label}`"
                    @keyup.enter="addArrayItem(variable.name)"
                  >
                    <template #append>
                      <el-button @click="addArrayItem(variable.name)">
                        添加
                      </el-button>
                    </template>
                  </el-input>
                </div>

                <span v-if="variable.description" class="variable-hint">
                  {{ variable.description }}
                </span>
              </el-form-item>
            </el-form>
          </div>

          <div class="action-buttons">
            <el-button @click="handleCancel">取消</el-button>
            <el-button type="primary" :loading="applying" @click="handleApply">
              应用模板
            </el-button>
          </div>
        </div>
      </el-col>

      <!-- 右侧：实时预览 -->
      <el-col :span="14">
        <div class="preview-panel">
          <h4>实时预览</h4>
          <el-tabs v-model="activeTab">
            <el-tab-pane label="标题" name="title">
              <div class="preview-content">
                <div
                  v-if="previewTitle"
                  v-html="formatPreview(previewTitle)"
                ></div>
                <el-empty
                  v-else
                  description="请填写变量查看预览"
                  :image-size="80"
                />
              </div>
            </el-tab-pane>
            <el-tab-pane label="内容" name="content">
              <div class="preview-content">
                <div
                  v-if="previewContent"
                  v-html="formatPreview(previewContent)"
                ></div>
                <el-empty
                  v-else
                  description="请填写变量查看预览"
                  :image-size="80"
                />
              </div>
            </el-tab-pane>
            <el-tab-pane
              v-if="template.summary_template"
              label="摘要"
              name="summary"
            >
              <div class="preview-content">
                <div
                  v-if="previewSummary"
                  v-html="formatPreview(previewSummary)"
                ></div>
                <el-empty
                  v-else
                  description="请填写变量查看预览"
                  :image-size="80"
                />
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch } from "vue";
import { ElMessage } from "element-plus";
import { Link } from "@element-plus/icons-vue";
import { templateApi } from "@/api/template";

const props = defineProps({
  template: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(["apply", "cancel"]);

// 状态
const formRef = ref(null);
const applying = ref(false);
const activeTab = ref("title");
const variableValues = reactive({});
const arrayInputs = reactive({});

// 初始化变量值
const initVariableValues = () => {
  props.template.variables?.forEach((variable) => {
    if (variable.type === "array") {
      variableValues[variable.name] = variable.default || [];
      arrayInputs[variable.name] = "";
    } else {
      variableValues[variable.name] = variable.default || "";
    }
  });
};

// 表单验证规则
const formRules = computed(() => {
  const rules = {};
  props.template.variables?.forEach((variable) => {
    if (variable.required) {
      rules[variable.name] = [
        {
          required: true,
          message: `请输入${variable.label}`,
          trigger: "blur",
        },
      ];
    }
  });
  return rules;
});

// 数组操作
const addArrayItem = (variableName) => {
  const value = arrayInputs[variableName]?.trim();
  if (value) {
    if (!variableValues[variableName]) {
      variableValues[variableName] = [];
    }
    variableValues[variableName].push(value);
    arrayInputs[variableName] = "";
  }
};

const removeArrayItem = (variableName, index) => {
  variableValues[variableName].splice(index, 1);
};

// 实时预览
const previewTitle = ref("");
const previewContent = ref("");
const previewSummary = ref("");

const updatePreview = async () => {
  try {
    // 简单的模板渲染（客户端）
    previewTitle.value = renderTemplate(
      props.template.title_template,
      variableValues,
    );
    previewContent.value = renderTemplate(
      props.template.content_template,
      variableValues,
    );
    if (props.template.summary_template) {
      previewSummary.value = renderTemplate(
        props.template.summary_template,
        variableValues,
      );
    }
  } catch (error) {
    console.error("预览渲染失败:", error);
  }
};

// 简单的模板渲染函数
const renderTemplate = (template, variables) => {
  let result = template;

  // 替换简单变量 {{variable}}
  Object.keys(variables).forEach((key) => {
    const value = variables[key];
    const regex = new RegExp(`\\{\\{\\s*${key}\\s*\\}\\}`, "g");

    if (Array.isArray(value)) {
      // 数组类型，暂时简单处理
      result = result.replace(regex, value.join(", "));
    } else {
      result = result.replace(regex, value || "");
    }
  });

  // 处理数组循环 {{#array}}...{{/array}}
  const arrayPattern = /\{\{#(\w+)\}\}([\s\S]*?)\{\{\/\1\}\}/g;
  result = result.replace(arrayPattern, (match, arrayName, content) => {
    const array = variables[arrayName];
    if (Array.isArray(array)) {
      return array
        .map((item) => {
          if (typeof item === "object") {
            let itemContent = content;
            Object.keys(item).forEach((key) => {
              itemContent = itemContent.replace(
                new RegExp(`\\{\\{${key}\\}\\}`, "g"),
                item[key] || "",
              );
            });
            return itemContent;
          } else {
            return content.replace(/\{\{\.\}\}/g, item);
          }
        })
        .join("\n");
    }
    return "";
  });

  return result;
};

// 格式化预览内容（保留换行和基本格式）
const formatPreview = (text) => {
  return text
    .replace(/\n/g, "<br>")
    .replace(/#{1,6}\s+(.+)/g, "<strong>$1</strong>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>");
};

// 监听变量变化，更新预览
watch(
  variableValues,
  () => {
    updatePreview();
  },
  { deep: true },
);

// 应用模板
const handleApply = async () => {
  try {
    await formRef.value?.validate();

    applying.value = true;
    const response = await templateApi.applyTemplate({
      template_id: props.template.id,
      variables: variableValues,
    });

    ElMessage.success("模板应用成功");
    emit("apply", props.template, response);
  } catch (error) {
    if (error !== false) {
      // 不是表单验证错误
      ElMessage.error("应用模板失败");
      console.error("应用模板失败:", error);
    }
  } finally {
    applying.value = false;
  }
};

// 取消
const handleCancel = () => {
  emit("cancel");
};

// 初始化
initVariableValues();
updatePreview();
</script>

<style scoped>
.template-preview {
  padding: 20px;
}

.template-detail h3 {
  margin: 0 0 12px 0;
  font-size: 20px;
}

.description {
  color: var(--color-text-regular);
  margin-bottom: 20px;
  line-height: 1.6;
}

.meta-info {
  margin-bottom: 24px;
}

.tags-section,
.variables-section {
  margin-bottom: 24px;
}

.tags-section h4,
.variables-section h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  font-weight: 600;
}

.variable-hint {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--color-text-secondary);
}

.action-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}

.preview-panel {
  position: sticky;
  top: 20px;
  background: var(--color-bg-page);
  border-radius: 8px;
  padding: 20px;
  height: calc(100vh - 200px);
  overflow-y: auto;
}

.preview-panel h4 {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
}

.preview-content {
  background: white;
  border-radius: 4px;
  padding: 20px;
  min-height: 300px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.preview-content :deep(strong) {
  font-weight: 600;
  color: var(--color-text-primary);
}

.preview-content :deep(em) {
  font-style: italic;
  color: var(--color-text-regular);
}
</style>
