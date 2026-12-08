/**
 * AI Visibility 页面测试共享 stubs（element-plus 透传 stub）
 *
 * 设计：stub 只负责「透传默认 slot / 渲染 label / title」，让上层页面文本可以被
 * wrapper.text() 扫描；scope slot（如 el-table-column 的 `{ row }`）在 stub 下
 * 不被调用，因此行级渲染断言放到具体组件（AIResultsCard）上做。
 */
import type { DefineComponent } from "vue";

/** 透传默认 slot 的 stub */
export function slotStub(name: string, extraTemplate = ""): DefineComponent {
  return {
    name,
    template: `<div class="${name.toLowerCase()}">${extraTemplate}<slot /></div>`,
  } as unknown as DefineComponent;
}

/** el-tooltip：透传 slot + content 渲染（可被文本扫描命中） */
export const elTooltipStub = {
  name: "ElTooltip",
  props: {
    content: { type: String, default: "" },
    disabled: { type: Boolean, default: false },
  },
  template: "<span class='el-tooltip'><slot />{{ content }}</span>",
};

/** el-tag：渲染 slot + type */
export const elTagStub = {
  name: "ElTag",
  props: { type: { type: String, default: "" } },
  template: "<span class='el-tag'><slot /></span>",
};

/** el-alert：渲染 title + slot */
export const elAlertStub = {
  name: "ElAlert",
  props: {
    title: { type: String, default: "" },
    type: { type: String, default: "" },
  },
  template:
    "<div class='el-alert'><span class='el-alert-title'>{{ title }}</span><slot /></div>",
};

/** el-button：渲染 slot + disabled/loading */
export const elButtonStub = {
  name: "ElButton",
  props: {
    disabled: { type: Boolean, default: false },
    loading: { type: Boolean, default: false },
    type: { type: String, default: "" },
    link: { type: Boolean, default: false },
  },
  template:
    "<button class='el-button' :disabled='disabled || loading'><slot /></button>",
};

/** el-skeleton：渲染 placeholder */
export const elSkeletonStub = {
  name: "ElSkeleton",
  props: { rows: { type: Number, default: 1 } },
  template: "<div class='el-skeleton'>skeleton</div>",
};

/** el-pagination：渲染内容 + 页码 */
export const elPaginationStub = {
  name: "ElPagination",
  props: {
    total: { type: Number, default: 0 },
    currentPage: { type: Number, default: 1 },
  },
  template: "<div class='el-pagination'>共 {{ total }} 条</div>",
};

/** el-empty：渲染 description */
export const elEmptyStub = {
  name: "ElEmpty",
  props: { description: { type: String, default: "" } },
  template: "<div class='el-empty'>{{ description }}<slot /></div>",
};

/** el-progress：渲染 percentage */
export const elProgressStub = {
  name: "ElProgress",
  props: { percentage: { type: Number, default: 0 } },
  template: "<div class='el-progress'>{{ percentage }}%</div>",
};

/** el-switch：渲染 value + 可触发 update:model-value */
export const elSwitchStub = {
  name: "ElSwitch",
  props: { modelValue: { type: Boolean, default: false } },
  emits: ["update:model-value"],
  template:
    "<button class='el-switch' type='button' :data-on='modelValue' @click='$emit(\"update:model-value\", !modelValue)'><slot /></button>",
};

/** el-link：渲染 slot */
export const elLinkStub = {
  name: "ElLink",
  props: { type: { type: String, default: "" } },
  template: "<a class='el-link'><slot /></a>",
};

/** el-icon：渲染 slot */
export const elIconStub = {
  name: "ElIcon",
  template: "<span class='el-icon'><slot /></span>",
};

/** el-input：渲染 value 占位 */
export const elInputStub = {
  name: "ElInput",
  props: {
    modelValue: { type: [String, Number], default: "" },
    placeholder: { type: String, default: "" },
    maxlength: { type: Number, default: undefined },
  },
  emits: ["update:model-value"],
  template:
    "<input class='el-input' :placeholder='placeholder' @input='$emit(\"update:model-value\", $event.target.value)' />",
};

/** el-select：渲染 slot（option stub 另行处理） */
export const elSelectStub = {
  name: "ElSelect",
  props: { modelValue: { type: [String, Number], default: "" } },
  emits: ["update:model-value"],
  template: "<div class='el-select'><slot /></div>",
};

/** el-option：渲染 label + disabled（问题集下拉用 disabled 区分可选项） */
export const elOptionStub = {
  name: "ElOption",
  props: {
    label: { type: String, default: "" },
    value: { type: [String, Number], default: "" },
    disabled: { type: Boolean, default: false },
  },
  template:
    "<div class='el-option' :data-disabled='String(disabled)'>{{ label }}</div>",
};

/** el-checkbox：渲染 slot + checked */
export const elCheckboxStub = {
  name: "ElCheckbox",
  props: { modelValue: { type: Boolean, default: false } },
  emits: ["update:model-value"],
  template:
    "<label class='el-checkbox'><input type='checkbox' :checked='modelValue' @change='$emit(\"update:model-value\", $event.target.checked)' /><slot /></label>",
};

/** router-link stub（测试环境无 router 实例） */
export const routerLinkStub = {
  name: "RouterLink",
  props: { to: { type: [String, Object], default: "" } },
  template: "<a class='router-link'><slot /></a>",
};

/** PageHeader：渲染 title/subtitle + extra slot（页面标题可被文本扫描命中） */
export const pageHeaderStub = {
  name: "PageHeader",
  props: {
    title: { type: String, default: "" },
    subtitle: { type: String, default: "" },
    icon: { type: [String, Object], default: null },
  },
  template:
    "<header class='page-header-stub'><h1 class='page-header-title'>{{ title }}</h1><p v-if='subtitle' class='page-header-subtitle'>{{ subtitle }}</p><div class='page-header-extra'><slot name='extra' /></div></header>",
};

/** el-drawer：透传 slot（内容直接可见，方便文本断言） */
export const elDrawerStub = {
  name: "ElDrawer",
  props: { modelValue: { type: Boolean, default: false } },
  emits: ["update:model-value"],
  template: "<div class='el-drawer' v-if='modelValue'><slot /></div>",
};

/** el-form：提供 validate 以便 submit 通过 */
export const elFormStub = {
  name: "ElForm",
  props: { model: { type: Object, default: () => ({}) } },
  methods: {
    validate: () => Promise.resolve(true),
    clearValidate: () => {},
  },
  template: "<form class='el-form'><slot /></form>",
};

/** el-form-item：渲染 slot + label */
export const elFormItemStub = {
  name: "ElFormItem",
  props: {
    label: { type: String, default: "" },
    prop: { type: String, default: "" },
  },
  template:
    "<div class='el-form-item'><span class='el-form-label'>{{ label }}</span><slot /></div>",
};

/** el-table：只透传 slot（不渲染行；行级渲染由 AIResultsCard 单测覆盖） */
export const elTableStub = {
  name: "ElTable",
  props: { data: { type: Array, default: () => [] } },
  template: "<div class='el-table'><slot /></div>",
};

/** el-table-column：只渲染 label，不渲染 scoped slot（避免 row=undefined 崩） */
export const elTableColumnStub = {
  name: "ElTableColumn",
  props: {
    label: { type: String, default: "" },
    prop: { type: String, default: "" },
  },
  template: "<div class='el-table-column'>{{ label }}</div>",
};

/** 页面级常用 stubs 集合 */
export const pageStubs = {
  "el-tooltip": elTooltipStub,
  "el-tag": elTagStub,
  "el-alert": elAlertStub,
  "el-button": elButtonStub,
  "el-skeleton": elSkeletonStub,
  "el-pagination": elPaginationStub,
  "el-empty": elEmptyStub,
  "el-progress": elProgressStub,
  "el-switch": elSwitchStub,
  "el-link": elLinkStub,
  "el-icon": elIconStub,
  "el-input": elInputStub,
  "el-select": elSelectStub,
  "el-option": elOptionStub,
  "el-checkbox": elCheckboxStub,
  "el-card": slotStub("ElCard"),
  "el-table": elTableStub,
  "el-table-column": elTableColumnStub,
  "el-drawer": elDrawerStub,
  "el-form": elFormStub,
  "el-form-item": elFormItemStub,
  PageHeader: pageHeaderStub,
  RouterLink: routerLinkStub,
};
