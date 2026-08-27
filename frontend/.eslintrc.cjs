/* eslint-env node */
require("@rushstack/eslint-patch/modern-module-resolution");

module.exports = {
  root: true,
  env: {
    browser: true,
    es2021: true,
    node: true,
  },
  extends: [
    "plugin:vue/vue3-recommended",
    "eslint:recommended",
    "@vue/eslint-config-prettier",
  ],
  parser: require.resolve("vue-eslint-parser"),
  parserOptions: {
    parser: require.resolve("@typescript-eslint/parser"),
    ecmaVersion: "latest",
    sourceType: "module",
  },
  rules: {
    // Vue specific rules
    "vue/multi-word-component-names": "off",
    "vue/no-v-html": "warn",
    "vue/require-default-prop": "off",
    "vue/require-prop-types": "off",
    "vue/no-unused-vars": "warn",
    "vue/no-mutating-props": "warn",
    "vue/require-explicit-emits": "off",
    "vue/no-parsing-error": "error",
    "vue/no-reserved-component-names": "warn",

    // General JavaScript rules
    "no-console": process.env.NODE_ENV === "production" ? "warn" : "off",
    "no-debugger": process.env.NODE_ENV === "production" ? "warn" : "off",
    "no-unused-vars": [
      "warn",
      {
        argsIgnorePattern: "^_",
        varsIgnorePattern: "^_",
      },
    ],
    "no-undef": "warn",
    "prefer-const": "warn",
    "no-var": "error",
    "no-empty": "warn",
    "no-prototype-builtins": "warn",
    "no-useless-escape": "warn",
    "no-case-declarations": "warn",
    "no-constant-condition": "warn",
  },
  globals: {
    defineProps: "readonly",
    defineEmits: "readonly",
    defineExpose: "readonly",
    withDefaults: "readonly",
    chrome: "readonly",
    app: "readonly",
  },
};
