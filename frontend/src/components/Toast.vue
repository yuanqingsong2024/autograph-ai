<template>
  <transition name="toast-slide">
    <div v-if="visible" class="toast" :class="typeClass">
      <span class="toast-icon ti" :class="iconClass"></span>
      <span class="toast-message">{{ message }}</span>
      <span class="toast-close ti ti-x" @click="close"></span>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";

const props = defineProps<{
  message: string;
  type?: "success" | "error" | "warning" | "info";
  duration?: number;
}>();

const emit = defineEmits<{
  close: [];
}>();

const visible = ref(true);
const typeClass = computed(() => `toast-${props.type || "info"}`);
const iconClass = computed(() => {
  switch (props.type) {
    case "success":
      return "ti-check";
    case "error":
      return "ti-x";
    case "warning":
      return "ti-alert-triangle";
    default:
      return "ti-info-circle";
  }
});

function close() {
  visible.value = false;
  emit("close");
}

if (props.duration) {
  setTimeout(close, props.duration);
}
</script>

<style scoped lang="scss">
.toast {
  position: fixed;
  top: 20px;
  right: 20px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: white;
  border-radius: 10px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  z-index: 10000;
  min-width: 280px;
  max-width: 400px;

  &.toast-success {
    border-left: 4px solid #52c97d;
    .toast-icon {
      color: #52c97d;
    }
  }

  &.toast-error {
    border-left: 4px solid #e05c5c;
    .toast-icon {
      color: #e05c5c;
    }
  }

  &.toast-warning {
    border-left: 4px solid #f5a623;
    .toast-icon {
      color: #f5a623;
    }
  }

  &.toast-info {
    border-left: 4px solid #4a90d9;
    .toast-icon {
      color: #4a90d9;
    }
  }
}

.toast-icon {
  font-size: 18px;
}

.toast-message {
  flex: 1;
  font-size: 13px;
  color: #2d3748;
}

.toast-close {
  font-size: 14px;
  color: #8a97a8;
  cursor: pointer;
  &:hover {
    color: #5a6778;
  }
}

.toast-slide-enter-active,
.toast-slide-leave-active {
  transition: all 0.3s ease;
}

.toast-slide-enter-from {
  opacity: 0;
  transform: translateX(100%);
}

.toast-slide-leave-to {
  opacity: 0;
  transform: translateX(100%);
}
</style>
