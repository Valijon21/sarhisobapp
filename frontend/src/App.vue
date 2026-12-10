<template>
  <div class="app-container">
    <!-- Wrap view with AppLayout dynamically if authenticated route -->
    <AppLayout v-if="requiresLayout">
      <router-view v-slot="{ Component }">
        <transition
          name="fade-slide"
          mode="out-in"
        >
          <component :is="Component" />
        </transition>
      </router-view>
    </AppLayout>

    <!-- Otherwise, render without layout wrapping (auth / 404 pages) -->
    <div
      v-else
      class="full-page-wrap"
    >
      <router-view v-slot="{ Component }">
        <transition
          name="fade-slide"
          mode="out-in"
        >
          <component :is="Component" />
        </transition>
      </router-view>
    </div>

    <AppToastContainer />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppLayout from './components/AppLayout.vue'
import AppToastContainer from './components/AppToastContainer.vue'

const route = useRoute()

const requiresLayout = computed(() => {
  return route.name && route.name !== 'login' && route.name !== 'register' && route.name !== 'not-found'
})
</script>

<style>
/* Reset container layout styles */
.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.full-page-wrap {
  width: 100%;
  min-height: 100vh;
}

/* Page transitions */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: opacity 0.12s ease-out, transform 0.12s ease-out;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
