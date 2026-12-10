<template>
  <div class="skeleton-list">
    <div 
      v-for="i in Number(rows)" 
      :key="i" 
      class="skeleton-row"
    >
      <div
        v-if="hasAvatar"
        class="skeleton-avatar"
      />
      <div class="skeleton-text-group">
        <div class="skeleton-title" />
        <div
          v-if="hasSubtitle"
          class="skeleton-subtitle"
        />
      </div>
      <div
        v-if="hasAction"
        class="skeleton-action"
      />
    </div>
  </div>
</template>

<script>
export default {
  name: 'SkeletonList',
  props: {
    rows: {
      type: [Number, String],
      default: 3
    },
    hasAvatar: {
      type: Boolean,
      default: false
    },
    hasSubtitle: {
      type: Boolean,
      default: true
    },
    hasAction: {
      type: Boolean,
      default: false
    }
  }
}
</script>

<style scoped>
.skeleton-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  width: 100%;
  box-sizing: border-box;
}

.skeleton-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem;
  background: rgba(30, 41, 59, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  box-sizing: border-box;
}

.skeleton-row::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0) 0%,
    rgba(255, 255, 255, 0.03) 50%,
    rgba(255, 255, 255, 0) 100%
  );
  animation: shimmer 1.5s infinite;
}

.skeleton-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}

.skeleton-text-group {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.skeleton-title {
  height: 16px;
  width: 40%;
  background: rgba(255, 255, 255, 0.08);
  border-radius: 4px;
}

.skeleton-subtitle {
  height: 12px;
  width: 75%;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
}

.skeleton-action {
  width: 60px;
  height: 28px;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.07);
  flex-shrink: 0;
}

@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}
</style>
