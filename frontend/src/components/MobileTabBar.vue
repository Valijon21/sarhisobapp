<template>
  <div class="mobile-tab-bar">
    <router-link
      v-for="tab in mainTabs"
      :key="tab.to"
      :to="tab.to"
      class="tab-item"
    >
      <component
        :is="tab.icon"
        class="tab-icon"
      />
      <span class="tab-label">{{ tab.label }}</span>
    </router-link>
    
    <button
      class="tab-item more-button"
      @click="$emit('toggle-more')"
    >
      <MenuIcon class="tab-icon" />
      <span class="tab-label">Barchasi</span>
    </button>
  </div>
</template>

<script>
import { 
  LayoutDashboard, 
  Calendar, 
  CheckSquare, 
  FileText, 
  MessageSquareCode, 
  Menu as MenuIcon 
} from 'lucide-vue-next'

export default {
  name: 'MobileTabBar',
  components: {
    MenuIcon
  },
  emits: ['toggle-more'],
  data() {
    return {
      mainTabs: [
        { to: '/', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/calendar', label: 'Taqvim', icon: Calendar },
        { to: '/habits', label: 'Odatlar', icon: CheckSquare },
        { to: '/notes', label: 'Eslatma', icon: FileText },
        { to: '/ai-assistant', label: 'AI Yordamchi', icon: MessageSquareCode }
      ]
    }
  }
}
</script>

<style scoped>
.mobile-tab-bar {
  display: none;
  position: fixed;
  bottom: 0;
  left: 0;
  width: 100vw;
  height: 64px;
  background: rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(20px);
  border-top: 1.5px solid rgba(255, 255, 255, 0.08);
  justify-content: space-around;
  align-items: center;
  z-index: 50;
  padding: 0 0.5rem;
  box-sizing: border-box;
}

.tab-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.25rem;
  color: #94a3b8;
  text-decoration: none;
  font-size: 0.65rem;
  font-weight: 600;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0.5rem 0rem;
  flex: 1;
  transition: all 0.2s ease;
}

.tab-icon {
  width: 20px;
  height: 20px;
  transition: transform 0.2s ease, color 0.2s ease;
}

.tab-item:hover,
.tab-item.router-link-active,
.tab-item.router-link-exact-active {
  color: var(--color-accent);
}

.tab-item:hover .tab-icon,
.tab-item.router-link-active .tab-icon,
.tab-item.router-link-exact-active .tab-icon {
  color: var(--color-accent);
  transform: translateY(-2px);
}

.more-button {
  outline: none;
}

@media (max-width: 768px) {
  .mobile-tab-bar {
    display: flex;
  }
}
</style>
