<template>
  <div class="toast-container">
    <transition-group name="toast">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        :class="['toast-card', toast.type]"
        @click="removeToast(toast.id)"
      >
        <span class="toast-icon">
          <span v-if="toast.type === 'success'">✔️</span>
          <span v-else-if="toast.type === 'error'">⚠️</span>
          <span v-else-if="toast.type === 'warning'">⚡</span>
          <span v-else>ℹ️</span>
        </span>
        <div class="toast-content">
          <p class="toast-message">
            {{ toast.message }}
          </p>
        </div>
        <button
          class="toast-close"
          @click.stop="removeToast(toast.id)"
        >
          &times;
        </button>
      </div>
    </transition-group>
  </div>
</template>

<script>
import { useToast } from '../composables/useToast'

export default {
  name: 'AppToastContainer',
  setup() {
    const { toasts, removeToast } = useToast()
    return {
      toasts,
      removeToast
    }
  }
}
</script>

<style scoped>
.toast-container {
  position: fixed;
  bottom: 1.5rem;
  right: 1.5rem;
  z-index: 99999;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 380px;
  max-width: calc(100vw - 3rem);
  pointer-events: none;
}

.toast-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem 2.5rem 1rem 1rem;
  background: rgba(30, 31, 36, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
  pointer-events: auto;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease;
}

.toast-card:hover {
  transform: translateY(-2px);
}

/* Border Accent Colors */
.toast-card.success {
  border-left: 4px solid #10b981;
  box-shadow: 0 10px 30px rgba(16, 185, 129, 0.15), 0 0 1px 1px rgba(16, 185, 129, 0.2);
}

.toast-card.error {
  border-left: 4px solid #f43f5e;
  box-shadow: 0 10px 30px rgba(244, 63, 94, 0.15), 0 0 1px 1px rgba(244, 63, 94, 0.2);
}

.toast-card.warning {
  border-left: 4px solid #f59e0b;
  box-shadow: 0 10px 30px rgba(245, 158, 11, 0.15), 0 0 1px 1px rgba(245, 158, 11, 0.2);
}

.toast-card.info {
  border-left: 4px solid #0ea5e9;
  box-shadow: 0 10px 30px rgba(14, 165, 233, 0.15), 0 0 1px 1px rgba(14, 165, 233, 0.2);
}

/* Icon / Content styles */
.toast-icon {
  font-size: 1.15rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.toast-content {
  flex-grow: 1;
  min-width: 0;
}

.toast-message {
  margin: 0;
  color: #f1f2f6;
  font-size: 0.875rem;
  font-weight: 500;
  line-height: 1.4;
  word-break: break-word;
}

.toast-close {
  position: absolute;
  top: 50%;
  right: 0.75rem;
  transform: translateY(-50%);
  background: transparent;
  border: none;
  font-size: 1.25rem;
  color: rgba(255, 255, 255, 0.4);
  cursor: pointer;
  padding: 0.25rem;
  line-height: 1;
  transition: color 0.15s ease;
}

.toast-close:hover {
  color: #fff;
}

/* Transition Group Animations */
.toast-enter-active,
.toast-leave-active {
  transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
}

.toast-enter-from {
  opacity: 0;
  transform: translateY(20px) scale(0.92);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(30px) scale(0.95);
}

/* Make exiting elements transition smoothly on height adjust */
.toast-move {
  transition: transform 0.35s ease;
}

/* Mobile optimizations */
@media (max-width: 480px) {
  .toast-container {
    bottom: 1rem;
    right: 1rem;
    left: 1rem;
    width: auto;
    max-width: none;
  }
}
</style>
