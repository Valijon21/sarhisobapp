<template>
  <header class="app-header">
    <div
      class="logo-area"
      @click="$router.push('/')"
    >
      <h1 class="logo">
        Sarhisob
      </h1>
      <span
        v-if="badge"
        class="badge"
      >{{ badge }}</span>
    </div>

    <!-- Optional header action slot (e.g. "Yangi odat +" button) -->
    <div class="header-actions">
      <!-- Quick AI Input Bar -->
      <div class="quick-ai-container">
        <input 
          v-model="aiPrompt"
          type="text"
          class="quick-ai-input"
          placeholder="AI Eslatma: 'Ertaga 15:00 uchrashuv'..."
          @keyup.enter="parseAIPrompt"
        >
        <button 
          class="ai-parse-btn" 
          :disabled="parsingAI"
          title="AI bilan yaratish"
          @click="parseAIPrompt"
        >
          <Wand2
            class="wand-icon"
            :class="{ spinning: parsingAI }"
          />
        </button>
      </div>

      <slot name="actions" />

      <!-- Notification bell trigger -->
      <div 
        ref="notifyWrapper"
        class="notification-trigger-wrapper"
      >
        <button 
          class="bell-btn"
          aria-label="Xabarnomalar"
          :aria-expanded="dropdownOpen"
          @click="toggleDropdown"
        >
          <Bell class="bell-icon" />
          <span 
            v-if="unreadCount > 0"
            class="bell-badge"
          >{{ unreadCount }}</span>
        </button>
        <transition name="dropdown">
          <NotificationPanel 
            v-if="dropdownOpen"
            @unread-update="unreadCount = $event"
          />
        </transition>
      </div>
    </div>


    <button
      class="mobile-nav-toggle"
      aria-label="Menu"
      @click="$emit('toggle-mobile-menu')"
    >
      <span
        class="hamburger-bar"
        :class="{ open: mobileMenuOpen }"
      />
      <span
        class="hamburger-bar"
        :class="{ open: mobileMenuOpen }"
      />
      <span
        class="hamburger-bar"
        :class="{ open: mobileMenuOpen }"
      />
    </button>
  </header>
</template>

<script>
import { Bell, Wand2 } from 'lucide-vue-next'
import NotificationPanel from './NotificationPanel.vue'
import axios from 'axios'
import { markRaw } from 'vue'
import { useToast } from '../composables/useToast'

const UNREAD_POLL_INTERVAL = 120000

export default {
  name: 'AppHeader',
  components: { 
    Bell, 
    Wand2,
    NotificationPanel 
  },
  props: {
    badge: {
      type: String,
      default: ''
    },
    mobileMenuOpen: {
      type: Boolean,
      default: false
    }
  },
  emits: ['toggle-mobile-menu'],
  data() {
    return {
      dropdownOpen: false,
      unreadCount: 0,
      unreadTimer: null,
      unreadRequest: null,
      aiPrompt: '',
      parsingAI: false
    }
  },
  watch: {
    dropdownOpen(open) {
      if (open) {
        this.unreadRequest?.abort()
      } else {
        this.refreshUnreadCount()
      }
    }
  },
  mounted() {
    document.addEventListener('click', this.handleClickOutside)
    document.addEventListener('visibilitychange', this.refreshUnreadCount)
    this.refreshUnreadCount()
    this.unreadTimer = setInterval(this.refreshUnreadCount, UNREAD_POLL_INTERVAL)
  },
  beforeUnmount() {
    document.removeEventListener('click', this.handleClickOutside)
    document.removeEventListener('visibilitychange', this.refreshUnreadCount)
    clearInterval(this.unreadTimer)
    this.unreadRequest?.abort()
  },
  methods: {
    async refreshUnreadCount() {
      if (this.dropdownOpen || document.hidden || (this.unreadRequest && !this.unreadRequest.signal.aborted)) return

      const request = markRaw(new AbortController())
      this.unreadRequest = request
      try {
        const { data } = await axios.get('/api/v1/notifications/unread-count/', { signal: request.signal })
        if (!request.signal.aborted && !this.dropdownOpen) this.unreadCount = data.unread_count
      } catch (err) {
        if (!request.signal.aborted) console.error('Xabarnomalar sonini yuklashda xatolik:', err)
      } finally {
        if (this.unreadRequest === request) this.unreadRequest = null
      }
    },

    async parseAIPrompt() {
      if (!this.aiPrompt.trim() || this.parsingAI) return
      this.parsingAI = true
      const toast = useToast()
      try {
        const response = await axios.post('/api/v1/ai/parse/', { prompt: this.aiPrompt })
        toast.success(response.data.reply || 'Muvaffaqiyatli yaratildi!')
        this.aiPrompt = ''
      } catch (err) {
        console.error('AI parse error:', err)
        toast.error("AI buyrug'ini bajarishda xatolik yuz berdi.")
      } finally {
        this.parsingAI = false
      }
    },

    toggleDropdown() {
      this.dropdownOpen = !this.dropdownOpen
    },
    handleClickOutside(e) {
      if (this.$refs.notifyWrapper && !this.$refs.notifyWrapper.contains(e.target)) {
        this.dropdownOpen = false
      }
    }
  }
}
</script>


<style scoped>
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 1.5rem;
  background: rgba(15, 23, 42, 0.4);
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.05); /* Shared premium dark line */
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
}

.logo {
  font-size: 1.5rem;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  margin: 0;
}

.badge {
  background: var(--color-accent-glow);
  border: 1px solid var(--color-accent);
  color: var(--color-accent);
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 500;
}

.header-actions {
  display: flex;
  align-items: center;
  margin-left: auto;
  margin-right: 1.5rem;
  gap: 1.2rem;
}

.quick-ai-container {
  display: flex;
  align-items: center;
  background: rgba(30, 41, 59, 0.7);
  border: 1px solid rgba(56, 189, 248, 0.25);
  border-radius: 9999px;
  padding: 0.25rem 0.5rem 0.25rem 1rem;
  transition: all 0.2s ease;
}

.quick-ai-container:focus-within {
  border-color: #38bdf8;
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.2);
}

.quick-ai-input {
  background: transparent;
  border: none;
  color: #f8fafc;
  font-size: 0.85rem;
  width: 220px;
  outline: none;
}

.quick-ai-input::placeholder {
  color: #64748b;
}

.ai-parse-btn {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  border: none;
  border-radius: 50%;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0f172a;
  cursor: pointer;
  transition: transform 0.2s ease;
}

.ai-parse-btn:hover {
  transform: scale(1.08);
}

.wand-icon {
  width: 16px;
  height: 16px;
}

.wand-icon.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}


.notification-trigger-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.bell-btn {
  background: transparent;
  border: none;
  color: #cbd5e1;
  cursor: pointer;
  padding: 0.55rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  transition: all 0.2s;
  position: relative;
  min-width: 44px;
  min-height: 44px;
  box-sizing: border-box;
}

.bell-btn:hover {
  background: rgba(255, 255, 255, 0.05);
  color: #f8fafc;
}

.bell-icon {
  width: 20px;
  height: 1.25rem;
}

.bell-badge {
  position: absolute;
  top: 2px;
  right: 2px;
  background: #f43f5e;
  color: #fff;
  font-size: 0.65rem;
  font-weight: 700;
  min-width: 14px;
  height: 0.875rem;
  padding: 0 3px;
  border-radius: 9999px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1.5px solid #1e293b;
  box-sizing: border-box;
}

/* Mobile hamburger view toggler display rules */
.mobile-nav-toggle {
  display: none;
  flex-direction: column;
  justify-content: space-between;
  width: 44px;
  height: 44px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 13px 10px;
  box-sizing: border-box;
  z-index: 110;
}

.hamburger-bar {
  width: 100%;
  height: 0.125rem;
  background-color: #cbd5e1;
  border-radius: 2px;
  transition: all 0.3s ease;
}

.hamburger-bar.open:nth-child(1) {
  transform: translateY(8px) rotate(45deg);
}

.hamburger-bar.open:nth-child(2) {
  opacity: 0;
}

.hamburger-bar.open:nth-child(3) {
  transform: translateY(-8px) rotate(-45deg);
}

/* Dropdown Animation */
.dropdown-enter-active,
.dropdown-leave-active {
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(8px) scale(0.96);
}

@media (max-width: 768px) {
  .mobile-nav-toggle {
    display: flex;
  }
}
</style>
