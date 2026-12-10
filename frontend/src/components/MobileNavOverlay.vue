<template>
  <div
    class="mobile-nav-overlay"
    :class="{ visible: visible }"
    @click.self="$emit('close')"
  >
    <nav class="mobile-navigation">
      <router-link
        v-for="link in navLinks"
        :key="link.to"
        :to="link.to"
        class="mobile-nav-link"
        @click="$emit('close')"
      >
        {{ link.label }}
      </router-link>
    </nav>
  </div>
</template>

<script>
export default {
  name: 'MobileNavOverlay',
  props: {
    visible: {
      type: Boolean,
      default: false
    }
  },
  emits: ['close'],
  data() {
    return {
      navLinks: [
        { to: '/', label: 'Boshqaruv (Dashboard)' },
        { to: '/calendar', label: 'Taqvim (Calendar)' },
        { to: '/habits', label: 'Odatlar (Habits)' },
        { to: '/notes', label: 'Eslatmalar (Notes)' },
        { to: '/ai-assistant', label: 'Yordamchi (AI Chat)' },
        { to: '/search', label: 'Qidiruv (Search)' },
        { to: '/analytics', label: 'Statistika (Analytics)' },
        { to: '/settings', label: 'Sozlamalar (Settings)' }
      ]
    }
  }
}
</script>

<style scoped>
.mobile-nav-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100dvh;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(20px);
  z-index: 100;
  display: flex;
  justify-content: center;
  align-items: center;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s ease;
}

.mobile-nav-overlay.visible {
  opacity: 1;
  pointer-events: auto;
}

.mobile-navigation {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  align-items: center;
  width: 80%;
  max-width: 320px;
}

.mobile-nav-link {
  text-decoration: none;
  font-size: 1.25rem;
  font-weight: 600;
  color: #cbd5e1;
  padding: 1rem 2rem;
  width: 100%;
  text-align: center;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.05);
  transition: all 0.2s ease;
  box-sizing: border-box;
}

.mobile-nav-link:hover,
.mobile-nav-link.router-link-active,
.mobile-nav-link.router-link-exact-active {
  color: #38bdf8;
  border-color: rgba(56, 189, 248, 0.3);
  background: rgba(56, 189, 248, 0.08);
  box-shadow: 0 0 15px rgba(56, 189, 248, 0.1);
  transform: translateY(-2px);
}
</style>
