import { computed, defineComponent, h, provide, type PropType } from "vue";
export const TABLE_ROWS = Symbol("tableRows");

export const tableStub = defineComponent({
  name: "ElTable",
  props: {
    data: {
      type: Array as PropType<Record<string, unknown>[]>,
      default: () => [],
    },
  },
  setup(props, { slots }) {
    provide(
      TABLE_ROWS,
      computed(() => props.data),
    );
    return () => h("div", { class: "el-table" }, slots.default?.());
  },
});
