<template>
  <aside 
    class="app-sidebar" 
    :class="{ collapsed: isCollapsed }"
  >
    <!-- Brand Area -->
    <div
      class="brand-area"
      @click="$router.push('/')"
    >
      <div class="logo-icon">
        S
      </div>
      <h1 class="logo-text">
        Sarhisob
      </h1>
    </div>

    <!-- Navigation Area -->
    <nav class="sidebar-navigation">
      <router-link
        v-for="link in navLinks"
        :key="link.to"
        v-title="link.label"
        :to="link.to"
        class="nav-item"
      >
        <component
          :is="link.icon"
          class="item-icon"
        />
        <span class="item-label">{{ link.label }}</span>
      </router-link>
    </nav>

    <!-- Bottom Profile Area -->
    <div class="profile-area">
      <div class="user-block">
        <div class="avatar">
          {{ userInitials }}
        </div>
        <div class="user-info">
          <span class="user-name">{{ userName }}</span>
          <span class="user-handle">{{ userHandle }}</span>
        </div>
      </div>
      <button
        class="logout-btn"
        title="Chiqish"
        @click="handleLogout"
      >
        <LogOut class="logout-icon" />
        <span class="logout-label">Tizimdan chiqish</span>
      </button>
    </div>

    <!-- Collapse Toggle Button (Desktop & Tablet only) -->
    <button
      class="collapse-toggle"
      @click="isCollapsed = !isCollapsed"
    >
      <span class="arrow">{{ isCollapsed ? '→' : '←' }}</span>
    </button>

    <Teleport to="body">
      <div
        v-if="showLogoutConfirm"
        class="custom-modal-overlay"
        @click="cancelLogout"
      >
        <div
          class="custom-modal-card"
          @click.stop
        >
          <div class="custom-modal-icon">
            🚪
          </div>

          <h3 class="custom-modal-title">
            Tizimdan chiqish
          </h3>

          <p class="custom-modal-text">
            Tizimdan chiqishni tasdiqlaysizmi?
          </p>

          <div class="custom-modal-actions">
            <button
              type="button"
              class="btn btn-secondary"
              @click="cancelLogout"
            >
              Bekor qilish
            </button>

            <button
              type="button"
              class="btn btn-danger"
              @click="confirmLogout"
            >
              Chiqish
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </aside>
</template>

<script>
import { 
  LayoutDashboard, 
  Calendar, 
  CheckSquare, 
  FileText, 
  MessageSquareCode, 
  Search, 
  BarChart3, 
  LogOut,
  Settings
} from 'lucide-vue-next'
import { useAuthStore } from '../stores/auth'

export default {
  name: 'AppSidebar',
  components: {
    LogOut
  },
  directives: {
    title: {
      mounted(el, binding) {
        el.setAttribute('title', binding.value)
      },
      updated(el, binding) {
        el.setAttribute('title', binding.value)
      }
    }
  },
  data() {
    return {
      isCollapsed: false,
      navLinks: [
        { to: '/', label: 'Boshqaruv', icon: LayoutDashboard },
        { to: '/calendar', label: 'Taqvim', icon: Calendar },
        { to: '/habits', label: 'Odatlar', icon: CheckSquare },
        { to: '/notes', label: 'Eslatmalar', icon: FileText },
        { to: '/ai-assistant', label: 'Yordamchi', icon: MessageSquareCode },
        { to: '/search', label: 'Qidiruv', icon: Search },
        { to: '/analytics', label: 'Statistika', icon: BarChart3 },
        { to: '/settings', label: 'Sozlamalar', icon: Settings }
      ],
      showLogoutConfirm: false
    }
  },
  computed: {
    authStore() {
      return useAuthStore()
    },
    user() {
      return this.authStore.user
    },
    userName() {
      if (!this.user) return 'Foydalanuvchi'
      const first = this.user.first_name || ''
      const last = this.user.last_name || ''
      return `${first} ${last}`.trim() || 'Foydalanuvchi'
    },
    userHandle() {
      if (!this.user || !this.user.telegram_handle) return '@sarhisob_user'
      return this.user.telegram_handle.startsWith('@') 
        ? this.user.telegram_handle 
        : `@${this.user.telegram_handle}`
    },
    userInitials() {
      if (!this.user) return 'U'
      const first = (this.user.first_name || '').charAt(0).toUpperCase()
      const last = (this.user.last_name || '').charAt(0).toUpperCase()
      return (first + last) || 'U'
    }
  },
  created() {
    if (this.authStore.isAuthenticated && !this.authStore.user) {
      this.authStore.fetchUserProfile().catch((err) => {
        console.error('Failed to fetch user profile on startup:', err)
      })
    }
  },
  methods: {
    handleLogout() {
      this.showLogoutConfirm = true
    },
    cancelLogout() {
      this.showLogoutConfirm = false
    },
    confirmLogout() {
      this.showLogoutConfirm = false
      this.authStore.logout()
      this.$router.push('/login')
    }
  }
}
</script>

<style scoped>
.app-sidebar {
  position: relative;
  width: 240px;
  background: rgba(15, 23, 42, 0.45);
  border-right: 1.5px solid rgba(255, 255, 255, 0.08);
  display: flex;
  flex-direction: column;
  padding: 1.5rem 1rem;
  box-sizing: border-box;
  transition: width 0.3s ease;
  z-index: 10;
}

.app-sidebar.collapsed {
  width: 70px;
}

/* Brand Area */
.brand-area {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0.5rem 1.5rem 0.5rem;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  overflow: hidden;
}

.logo-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: #0f172a;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 1.25rem;
  flex-shrink: 0;
  box-shadow: 0 0 15px rgba(56, 189, 248, 0.2);
}

.logo-text {
  font-size: 1.4rem;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  margin: 0;
  white-space: nowrap;
  opacity: 1;
  transition: opacity 0.2s ease;
}

.collapsed .logo-text {
  opacity: 0;
  pointer-events: none;
}

/* Navigation */
.sidebar-navigation {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  margin-top: 1.5rem;
  flex: 1;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  color: #cbd5e1;
  text-decoration: none;
  font-size: 0.95rem;
  font-weight: 600;
  padding: 0.7rem 0.75rem;
  border-radius: 10px;
  background: transparent;
  border: 1.5px solid transparent;
  box-sizing: border-box;
  transition: all 0.2s ease;
  white-space: nowrap;
  overflow: hidden;
}

.item-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  color: #94a3b8;
  transition: color 0.2s ease;
}

.item-label {
  opacity: 1;
  transition: opacity 0.2s ease;
}

.collapsed .item-label {
  opacity: 0;
  pointer-events: none;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.03);
  color: #f8fafc;
}

.nav-item:hover .item-icon {
  color: #cbd5e1;
}

.nav-item.router-link-active,
.nav-item.router-link-exact-active {
  background: var(--color-accent-glow);
  color: var(--color-accent);
  border-color: var(--color-accent);
  box-shadow: 0 0 15px var(--color-accent-glow);
}

.nav-item.router-link-active .item-icon,
.nav-item.router-link-exact-active .item-icon {
  color: var(--color-accent);
}

/* Profile Area */
.profile-area {
  margin-top: auto;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
  padding-top: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  overflow: hidden;
}

.user-block {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #cbd5e1;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.95rem;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
  opacity: 1;
  transition: opacity 0.2s ease;
}

.collapsed .user-info {
  opacity: 0;
  pointer-events: none;
}

.user-name {
  color: #f8fafc;
  font-size: 0.9rem;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-handle {
  color: #64748b;
  font-size: 0.75rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout-btn {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background: rgba(239, 68, 68, 0.08);
  border: 1.5px solid rgba(239, 68, 68, 0.15);
  color: #f87171;
  font-size: 0.85rem;
  font-weight: 600;
  padding: 0.65rem;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  justify-content: center;
}

.logout-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.logout-label {
  opacity: 1;
  transition: opacity 0.2s ease;
  white-space: nowrap;
}

.collapsed .logout-label {
  display: none;
}

.collapsed .logout-btn {
  border-color: transparent;
  background: rgba(239, 68, 68, 0.1);
  padding: 0.65rem;
}

.logout-btn:hover {
  background: rgba(239, 68, 68, 0.15);
  border-color: rgba(239, 68, 68, 0.3);
  color: #ef4444;
}

/* Toggle arrow button */
.collapse-toggle {
  position: absolute;
  top: 50%;
  right: -13px;
  transform: translateY(-50%);
  width: 25px;
  height: 25px;
  border-radius: 50%;
  background: #1e293b;
  border: 1.5px solid rgba(255, 255, 255, 0.08);
  color: #cbd5e1;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 15;
  box-shadow: 0 0 10px rgba(0, 0, 0, 0.3);
  transition: background-color 0.2s;
}

.collapse-toggle:hover {
  background: #334155;
  color: var(--color-accent);
}

@media (max-width: 1024px) {
  /* Auto-collapse on tablet screens */
  .app-sidebar {
    width: 70px;
  }
  .app-sidebar .logo-text,
  .app-sidebar .item-label,
  .app-sidebar .user-info,
  .app-sidebar .logout-label {
    opacity: 0;
    pointer-events: none;
    display: none;
  }
  .app-sidebar .logout-btn {
    border-color: transparent;
    background: rgba(239, 68, 68, 0.1);
    padding: 0.65rem;
  }
}

@media (max-width: 768px) {
  /* Non-visible under mobile: mobile tab bar will render */
  .app-sidebar {
    display: none;
  }
}
</style>
