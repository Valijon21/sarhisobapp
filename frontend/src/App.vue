<template>
  <div class="app-container">
    <router-view v-slot="{ Component }">
      <transition
        name="fade-slide"
        mode="out-in"
      >
        <component :is="Component" />
      </transition>
    </router-view>
    <AppToastContainer />
  </div>
</template>

<script setup>
import AppToastContainer from './components/AppToastContainer.vue'
</script>

<style>
/* Reset container layout styles */
.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

/* Page transitions */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: opacity 0.22s ease, transform 0.22s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
