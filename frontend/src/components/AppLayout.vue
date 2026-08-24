<template>
  <div
    class="app-layout"
    :data-accent="accentColor"
  >
    <!-- Left Sidebar for Desktop/Tablet -->
    <AppSidebar />

    <div class="app-content">
      <!-- Top Header (Mobile context bar) -->
      <AppHeader
        :badge="badge"
        :mobile-menu-open="mobileMenuOpen"
        @toggle-mobile-menu="mobileMenuOpen = !mobileMenuOpen"
      />

      <!-- Main Page Slot Content -->
      <main class="app-main">
        <slot />
      </main>

      <!-- Bottom Tab Bar for Mobile -->
      <MobileTabBar @toggle-more="mobileMenuOpen = !mobileMenuOpen" />
    </div>

    <!-- Mobile Screen 'More' Drawer Menu -->
    <MobileNavOverlay
      :visible="mobileMenuOpen"
      @close="mobileMenuOpen = false"
    />
  </div>
</template>

<script>
import AppSidebar from './AppSidebar.vue'
import AppHeader from './AppHeader.vue'
import MobileTabBar from './MobileTabBar.vue'
import MobileNavOverlay from './MobileNavOverlay.vue'

export default {
  name: 'AppLayout',
  components: { 
    AppSidebar, 
    AppHeader, 
    MobileTabBar, 
    MobileNavOverlay 
  },
  props: {
    badge: {
      type: String,
      default: ''
    }
  },
  data() {
    return {
      mobileMenuOpen: false
    }
  },
  computed: {
    accentColor() {
      const name = this.$route.name
      switch (name) {
        case 'dashboard':
          return 'sky'
        case 'calendar':
          return 'ocean'
        case 'habits':
          return 'emerald'
        case 'notes':
          return 'amber'
        case 'ai-assistant':
          return 'pink'
        case 'search':
          return 'teal'
        case 'analytics':
          return 'indigo'
        default:
          return 'sky'
      }
    }
  }
}
</script>

<style scoped>
.app-layout {
  width: 100%;
  height: 100dvh;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(12px);
  color: var(--color-text-primary, #f8fafc);
  overflow: hidden;
  display: flex;
  flex-direction: row;
}

.app-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100dvh;
}

.app-main {
  position: relative;
  flex: 1;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.15);
}

@media (max-width: 768px) {
  .app-layout {
    flex-direction: column;
  }
  .app-content {
    padding-bottom: 64px; /* Space for the fixed bottom tab bar */
    box-sizing: border-box;
  }
}
</style>
