/// <reference types="vite/client" />

/**
 * Vue 单文件组件类型声明
 * 使 TypeScript 能正确识别 .vue 文件的导入
 */
declare module "*.vue" {
    import type { DefineComponent } from "vue";
    const component: DefineComponent<
        Record<string, unknown>,
        Record<string, unknown>,
        unknown
    >;
    export default component;
}

/**
 * 环境变量类型声明
 */
interface ImportMetaEnv {
    readonly VITE_API_BASE_URL: string;
    readonly VITE_APP_TITLE: string;
}

interface ImportMeta {
    readonly env: ImportMetaEnv;
}
