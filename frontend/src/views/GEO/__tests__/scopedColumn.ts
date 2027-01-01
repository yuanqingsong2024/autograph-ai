import { computed, defineComponent, h, inject, type ComputedRef } from "vue";
import { TABLE_ROWS } from "./scopedRows";
export function scopedColumn(fallback: Record<string, unknown>[] = []) {
  const columnStub = defineComponent({
    name: "ElTableColumn",
    props: {
      label: { type: String, default: "" },
      prop: { type: String, default: "" },
      width: { type: [String, Number], default: "" },
    },
    setup(props, { slots }) {
      const rows = inject<ComputedRef<Record<string, unknown>[]>>(
        TABLE_ROWS,
        computed(() => []),
      );
      // 无 scoped slot 的列（纯 prop 列）直接跳过渲染
      if (!slots.default) return () => h("div", { class: "el-table-column" });

      return () =>
        h(
          "div",
          { class: "el-table-column", "data-label": props.label },
          (rows.value.length ? rows.value : fallback).map((row, i) =>
            h(
              "div",
              { class: "el-table-row", key: i },
              slots.default!({ row }),
            ),
          ),
        );
    },
  });

  return columnStub;
}
