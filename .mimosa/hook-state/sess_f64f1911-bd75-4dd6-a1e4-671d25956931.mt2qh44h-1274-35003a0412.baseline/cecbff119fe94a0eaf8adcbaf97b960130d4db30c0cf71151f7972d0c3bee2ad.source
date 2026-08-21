import { defineStore } from "pinia";
import { ref } from "vue";
import { createLogger } from "@/utils/logger";

const log = createLogger("EventBus");

// ==================== 类型定义 ====================

type EventCategory = "collection" | "generation" | "publishing";

interface EventData {
    type: string;
    data: unknown;
    timestamp: number;
}

type EventCallback = (event: EventData) => void;

// ==================== 事件类型常量 ====================

export const DATA_CHANGE_EVENTS = {
    COLLECTION_COMPLETE: "collection:complete",
    COLLECTION_UPDATE: "collection:update",
    GENERATION_COMPLETE: "generation:complete",
    GENERATION_UPDATE: "generation:update",
    PUBLISHING_COMPLETE: "publishing:complete",
    PUBLISHING_UPDATE: "publishing:update",
    CONTEXT_UPDATE: "context:update",
} as const;

// ==================== Store 定义 ====================

export const useEventBusStore = defineStore("eventBus", () => {
    const eventListeners = ref(new Map<string, Set<EventCallback>>());

    const lastDataChangeEvents = ref<Record<EventCategory, EventData | null>>({
        collection: null,
        generation: null,
        publishing: null,
    });

    const dataSyncVersion = ref<Record<EventCategory, number>>({
        collection: 0,
        generation: 0,
        publishing: 0,
    });

    function subscribeToDataChange(
        eventType: string,
        callback: EventCallback,
    ): () => void {
        if (!eventListeners.value.has(eventType)) {
            eventListeners.value.set(eventType, new Set());
        }
        eventListeners.value.get(eventType)!.add(callback);

        return () => {
            eventListeners.value.get(eventType)?.delete(callback);
        };
    }

    function broadcastDataChange(eventType: string, data: unknown): void {
        const eventData: EventData = {
            type: eventType,
            data,
            timestamp: Date.now(),
        };

        const category = eventType.split(":")[0] as EventCategory;
        if (["collection", "generation", "publishing"].includes(category)) {
            lastDataChangeEvents.value[category] = eventData;
            dataSyncVersion.value[category]++;
        }

        // 通知所有订阅者
        const notify = (listeners: Set<EventCallback> | undefined): void => {
            listeners?.forEach((callback) => {
                try {
                    callback(eventData);
                } catch (error) {
                    log.error("Error in event listener:", error);
                }
            });
        };

        notify(eventListeners.value.get(eventType));
        notify(eventListeners.value.get("*"));
    }

    function getLastDataChangeEvent(category: EventCategory): EventData | null {
        return lastDataChangeEvents.value[category] || null;
    }

    function getDataSyncVersion(category: EventCategory): number {
        return dataSyncVersion.value[category] || 0;
    }

    function clearAllEventListeners(): void {
        eventListeners.value.clear();
    }

    return {
        lastDataChangeEvents, dataSyncVersion,
        subscribeToDataChange, broadcastDataChange,
        getLastDataChangeEvent, getDataSyncVersion,
        clearAllEventListeners,
    };
});
