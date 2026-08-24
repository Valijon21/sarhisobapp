<template>
  <div
    class="skeleton-card"
    :style="{ height: height }"
  >
    <div class="skeleton-shimmer" />
  </div>
</template>

<script>
export default {
  name: 'SkeletonCard',
  props: {
    height: {
      type: String,
      default: '200px'
    }
  }
}
</script>

<style scoped>
.skeleton-card {
  position: relative;
  width: 100%;
  background: rgba(30, 41, 59, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: var(--rounded-card, 20px);
  overflow: hidden;
  box-sizing: border-box;
}

.skeleton-shimmer {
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

@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}
</style>
