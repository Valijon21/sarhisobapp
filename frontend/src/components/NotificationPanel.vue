<template>
  <div class="notification-dropdown">
    <div class="dropdown-header">
      <h3>Xabarnomalar</h3>
      <button
        v-if="notifications.some(n => !n.is_read)"
        class="mark-all-btn"
        @click="markAllAsRead"
      >
        Hammasini o'qilgan qilish
      </button>
    </div>

    <div class="dropdown-body">
      <div
        v-if="loading"
        class="notification-loading"
      >
        Yuklanmoqda...
      </div>
      <div
        v-else-if="notifications.length === 0"
        class="notification-empty"
      >
        Hozircha xabarnomalar yo'q.
      </div>
      <div
        v-else
        class="notification-list"
      >
        <div
          v-for="item in notifications"
          :key="item.id"
          :class="['notification-item', { unread: !item.is_read }]"
          @click="markAsRead(item)"
        >
          <span
            v-if="!item.is_read"
            class="item-status-dot"
          />
          <div class="item-content">
            <h4 class="item-title">
              {{ item.title }}
            </h4>
            <p class="item-msg">
              {{ item.message }}
            </p>
            <span class="item-time">{{ formatTime(item.created_at) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { useToast } from '../composables/useToast'
import { speak } from '../composables/useSpeech'

export default {
  name: 'NotificationPanel',
  emits: ['unread-update'],
  data() {
    return {
      notifications: [],
      loading: false,
      intervalId: null
    }
  },
  mounted() {
    this.fetchNotifications()
    // Poll every 30 seconds
    this.intervalId = setInterval(this.fetchNotifications, 30000)
  },
  beforeUnmount() {
    if (this.intervalId) {
      clearInterval(this.intervalId)
    }
  },
  methods: {
    playNotificationChime() {
      try {
        const AudioContext = window.AudioContext || window.webkitAudioContext
        if (!AudioContext) return

        const ctx = new AudioContext()
        const now = ctx.currentTime

        // Crisp chime note 1
        const osc1 = ctx.createOscillator()
        const gain1 = ctx.createGain()
        osc1.type = 'sine'
        osc1.frequency.setValueAtTime(880, now) // A5 note
        gain1.gain.setValueAtTime(0.08, now)
        gain1.gain.exponentialRampToValueAtTime(0.001, now + 0.4)
        osc1.connect(gain1)
        gain1.connect(ctx.destination)
        osc1.start(now)
        osc1.stop(now + 0.45)

        // E6 note slightly delayed
        const osc2 = ctx.createOscillator()
        const gain2 = ctx.createGain()
        osc2.type = 'sine'
        osc2.frequency.setValueAtTime(1320, now + 0.12) // E6
        gain2.gain.setValueAtTime(0.12, now + 0.12)
        gain2.gain.exponentialRampToValueAtTime(0.001, now + 0.5)
        osc2.connect(gain2)
        gain2.connect(ctx.destination)
        osc2.start(now + 0.12)
        osc2.stop(now + 0.6)
      } catch (err) {
        console.warn('Audio synthesis failed:', err)
      }
    },
    async fetchNotifications() {
      const isInitial = this.notifications.length === 0
      if (isInitial) {
        this.loading = true
      }
      try {
        // no headers
        const res = await axios.get('/api/v1/notifications/')

        const oldIds = new Set(this.notifications.map(n => n.id))
        const newUnreads = res.data.filter(n => !n.is_read && !oldIds.has(n.id))

        this.notifications = res.data
        const unreadCount = this.notifications.filter(n => !n.is_read).length
        this.$emit('unread-update', unreadCount)

        if (newUnreads.length > 0 && !isInitial) {
          const toast = useToast()
          newUnreads.forEach(n => {
            toast.info(`${n.title}: ${n.message}`)
          })
          this.playNotificationChime()
          // One voice at a time: read only the newest notification.
          speak(`Eslatma: ${newUnreads[0].title}`)
        }
      } catch (err) {
        console.error('Xabarlarni yuklashda xatolik:', err)
      } finally {
        this.loading = false
      }
    },
    async markAsRead(item) {
      if (item.is_read) return
      try {
        // no headers
        await axios.post(`/api/v1/notifications/${item.id}/read/`, {})
        item.is_read = true
        const unreadCount = this.notifications.filter(n => !n.is_read).length
        this.$emit('unread-update', unreadCount)
      } catch (err) {
        console.error('Xabarni o‘qilgan deb belgilashda xatolik:', err)
      }
    },
    async markAllAsRead() {
      const toast = useToast()
      try {
        // no headers
        await axios.post('/api/v1/notifications/read-all/', {})
        this.notifications.forEach(n => {
          n.is_read = true
        })
        this.$emit('unread-update', 0)
        toast.success("Barcha xabarlar o'qildi deb belgilandi")
      } catch (err) {
        console.error('Barcha xabarlarni o‘qilgan deb belgilashda xatolik:', err)
        toast.error("Amal bajarilmadi.")
      }
    },
    formatTime(val) {
      if (!val) return ''
      const d = new Date(val)
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' ' + d.toLocaleDateString([], { month: 'short', day: 'numeric' })
    }
  }
}
</script>

<style scoped>
.notification-dropdown {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  width: 320px;
  max-width: calc(100vw - 2rem);
  background: rgba(30, 41, 59, 0.95);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
  z-index: 50;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.dropdown-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.85rem 1rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.dropdown-header h3 {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 700;
  color: #f8fafc;
}

.mark-all-btn {
  background: transparent;
  border: none;
  font-size: 0.75rem;
  font-weight: 600;
  color: #38bdf8;
  cursor: pointer;
  padding: 0.2rem;
  transition: opacity 0.15s;
}

.mark-all-btn:hover {
  opacity: 0.8;
}

.dropdown-body {
  max-height: 350px;
  overflow-y: auto;
}

.notification-loading,
.notification-empty {
  padding: 2rem 1rem;
  text-align: center;
  font-size: 0.85rem;
  color: #94a3b8;
}

.notification-list {
  display: flex;
  flex-direction: column;
}

.notification-item {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  cursor: pointer;
  transition: background 0.15s;
}

.notification-item:hover {
  background: rgba(255, 255, 255, 0.02);
}

.notification-item.unread {
  background: rgba(56, 189, 248, 0.03);
}

.item-status-dot {
  width: 6px;
  height: 6px;
  background: #f43f5e;
  border-radius: 50%;
  margin-top: 0.5rem;
  flex-shrink: 0;
}

.item-content {
  flex: 1;
  min-width: 0;
}

.item-title {
  margin: 0 0 0.2rem 0;
  font-size: 0.85rem;
  font-weight: 700;
  color: #f8fafc;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-msg {
  margin: 0 0 0.35rem 0;
  font-size: 0.8rem;
  color: #cbd5e1;
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.item-time {
  font-size: 0.7rem;
  color: #64748b;
}

/* Custom scroll for notification list */
.dropdown-body::-webkit-scrollbar {
  width: 4px;
}
.dropdown-body::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.12);
  border-radius: 99px;
}
</style>
