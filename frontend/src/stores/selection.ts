import { defineStore } from "pinia";
import { ref, computed } from "vue";

// ==================== 类型定义 ====================

type ItemId = string | number;

interface ContextMenuPosition {
    x: number;
    y: number;
}

interface ContextMenuItem {
    label: string;
    icon?: string;
    action: () => void;
    disabled?: boolean;
    divider?: boolean;
}

interface Operation {
    id?: string;
    type: string;
    description?: string;
    timestamp?: number;
    undo?: () => void;
    redo?: () => void;
    [key: string]: unknown;
}

interface Shortcut {
    id: string;
    keys: string;
    description?: string;
    action?: () => void;
    [key: string]: unknown;
}

// ==================== Store 定义 ====================

export const useSelectionStore = defineStore("selection", () => {
    // 批量选择状态
    const selectedItems = ref(new Set<ItemId>());
    const selectionMode = ref(false);

    // 操作历史状态
    const operationHistory = ref<Operation[]>([]);
    const currentHistoryIndex = ref(-1);
    const maxHistorySize = ref(50);

    // 快捷键状态
    const shortcuts = ref<Record<string, Shortcut>>({});
    const shortcutsEnabled = ref(true);

    // 右键菜单状态
    const contextMenuVisible = ref(false);
    const contextMenuPosition = ref<ContextMenuPosition>({ x: 0, y: 0 });
    const contextMenuItems = ref<ContextMenuItem[]>([]);

    // 拖拽状态
    const isDragging = ref(false);
    const draggedItem = ref<unknown>(null);

    // Getters
    const selectedCount = computed(() => selectedItems.value.size);
    const canUndo = computed(() => currentHistoryIndex.value >= 0);
    const canRedo = computed(
        () => currentHistoryIndex.value < operationHistory.value.length - 1,
    );
    const hasSelection = computed(() => selectedItems.value.size > 0);

    // 批量选择
    function selectItem(id: ItemId): void {
        selectedItems.value.add(id);
    }

    function deselectItem(id: ItemId): void {
        selectedItems.value.delete(id);
    }

    function toggleItem(id: ItemId): void {
        if (selectedItems.value.has(id)) {
            selectedItems.value.delete(id);
        } else {
            selectedItems.value.add(id);
        }
    }

    function selectAll(items: Array<{ id: ItemId } | ItemId>): void {
        items.forEach((item) => {
            const id = typeof item === "object" ? item.id : item;
            selectedItems.value.add(id);
        });
    }

    function clearSelection(): void {
        selectedItems.value.clear();
        selectionMode.value = false;
    }

    function setSelectionMode(enabled: boolean): void {
        selectionMode.value = enabled;
        if (!enabled) clearSelection();
    }

    // 操作历史
    function recordOperation(operation: Omit<Operation, "timestamp">): void {
        if (currentHistoryIndex.value < operationHistory.value.length - 1) {
            operationHistory.value = operationHistory.value.slice(
                0,
                currentHistoryIndex.value + 1,
            );
        }

        operationHistory.value.push({ ...operation, timestamp: Date.now() } as Operation);

        if (operationHistory.value.length > maxHistorySize.value) {
            operationHistory.value.shift();
        } else {
            currentHistoryIndex.value++;
        }
    }

    function undo(): Operation | null {
        if (!canUndo.value) return null;
        const operation = operationHistory.value[currentHistoryIndex.value];
        currentHistoryIndex.value--;
        operation.undo?.();
        return operation;
    }

    function redo(): Operation | null {
        if (!canRedo.value) return null;
        currentHistoryIndex.value++;
        const operation = operationHistory.value[currentHistoryIndex.value];
        operation.redo?.();
        return operation;
    }

    function clearHistory(): void {
        operationHistory.value = [];
        currentHistoryIndex.value = -1;
    }

    function getHistory(limit = 10): Operation[] {
        return operationHistory.value.slice(-limit);
    }

    // 快捷键
    function registerShortcut(shortcut: Shortcut): void {
        shortcuts.value[shortcut.id] = shortcut;
    }

    function unregisterShortcut(id: string): void {
        delete shortcuts.value[id];
    }

    function updateShortcut(id: string, keys: string): void {
        if (shortcuts.value[id]) {
            shortcuts.value[id].keys = keys;
        }
    }

    function getShortcuts(): Shortcut[] {
        return Object.values(shortcuts.value);
    }

    function setShortcutsEnabled(enabled: boolean): void {
        shortcutsEnabled.value = enabled;
    }

    // 右键菜单
    function showContextMenu(
        position: ContextMenuPosition,
        items: ContextMenuItem[],
    ): void {
        contextMenuPosition.value = position;
        contextMenuItems.value = items;
        contextMenuVisible.value = true;
    }

    function hideContextMenu(): void {
        contextMenuVisible.value = false;
        contextMenuItems.value = [];
    }

    // 拖拽
    function startDrag(item: unknown): void {
        isDragging.value = true;
        draggedItem.value = item;
    }

    function endDrag(): void {
        isDragging.value = false;
        draggedItem.value = null;
    }

    return {
        selectedItems, selectionMode,
        operationHistory, currentHistoryIndex, maxHistorySize,
        shortcuts, shortcutsEnabled,
        contextMenuVisible, contextMenuPosition, contextMenuItems,
        isDragging, draggedItem,
        selectedCount, canUndo, canRedo, hasSelection,
        selectItem, deselectItem, toggleItem, selectAll,
        clearSelection, setSelectionMode,
        recordOperation, undo, redo, clearHistory, getHistory,
        registerShortcut, unregisterShortcut, updateShortcut,
        getShortcuts, setShortcutsEnabled,
        showContextMenu, hideContextMenu,
        startDrag, endDrag,
    };
});
