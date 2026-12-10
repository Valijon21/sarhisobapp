<template>
  <div class="settings-container">
    <!-- Loading indicator -->
    <div
      v-if="loading"
      class="loading-state"
    >
      <SkeletonCard :rows="4" />
    </div>

    <div
      v-else
      class="settings-content"
    >
      <!-- Settings tabs header -->
      <div class="settings-tabs">
        <button
          :class="['tab-btn', { active: activeTab === 'profile' }]"
          @click="activeTab = 'profile'"
        >
          Profil sozlamalari
        </button>
        <button
          :class="['tab-btn', { active: activeTab === 'notifications' }]"
          @click="activeTab = 'notifications'"
        >
          Bildirishnomalar
        </button>
        <button
          :class="['tab-btn', { active: activeTab === 'sessions' }]"
          @click="activeTab = 'sessions'"
        >
          Faol seanslar
        </button>
      </div>

      <!-- TAB 1: Profile Settings -->
      <div
        v-if="activeTab === 'profile'"
        class="tab-panel"
      >
        <form
          class="settings-form"
          @submit.prevent="saveProfile"
        >
          <h3 class="panel-title">
            Profil ma'lumotlari
          </h3>
            
          <div class="form-group grid-2">
            <div>
              <label>Ism</label>
              <input
                v-model="profile.first_name"
                type="text"
                placeholder="Ismingiz..."
                class="form-input"
              >
            </div>
            <div>
              <label>Familiya</label>
              <input
                v-model="profile.last_name"
                type="text"
                placeholder="Familiyangiz..."
                class="form-input"
              >
            </div>
          </div>

          <div class="form-group">
            <label>Telegram taxallusi (Username)</label>
            <input
              v-model="profile.telegram_handle"
              type="text"
              placeholder="Telegram @handle..."
              class="form-input"
            >
          </div>

          <div class="form-group">
            <label>Elektron pochta (Faqat ko'rish uchun)</label>
            <input
              type="email"
              :value="profile.email"
              disabled
              class="form-input disabled-input"
            >
          </div>

          <div class="form-group">
            <label>Telegram ID (Faqat ko'rish uchun)</label>
            <input
              type="text"
              :value="profile.telegram_chat_id || 'Ulanmagan'"
              disabled
              class="form-input disabled-input"
            >
          </div>

          <button
            type="submit"
            class="btn btn-primary"
            :disabled="saving"
          >
            {{ saving ? 'Saqlanmoqda...' : 'Profilni saqlash' }}
          </button>
        </form>
      </div>

      <!-- TAB 2: Notifications & System -->
      <div
        v-if="activeTab === 'notifications'"
        class="tab-panel"
      >
        <form
          class="settings-form"
          @submit.prevent="saveNotifications"
        >
          <h3 class="panel-title">
            Tizim va bildirishnomalar
          </h3>

          <div class="form-group">
            <label>Vaqt mintaqasi (Timezone)</label>
            <select
              v-model="profile.timezone"
              class="form-select"
            >
              <option value="Asia/Tashkent">
                Asia/Tashkent (Toshkent vaqti)
              </option>
              <option value="UTC">
                UTC (Universal vaqt)
              </option>
              <option value="Europe/London">
                Europe/London (London vaqti)
              </option>
              <option value="Europe/Moscow">
                Europe/Moscow (Moskva vaqti)
              </option>
              <option value="America/New_York">
                America/New_York (Nyu-York vaqti)
              </option>
              <option value="Asia/Tokyo">
                Asia/Tokyo (Tokio vaqti)
              </option>
            </select>
            <p class="field-help">
              Agar ro'yxatda bo'lmasa, IANA stringni qo'lda kiritishingiz mumkin:
            </p>
            <input
              v-model="profile.timezone"
              type="text"
              placeholder="Masalan: Asia/Tashkent"
              class="form-input mt-2"
            >
          </div>

          <div class="form-group checkboxes-group">
            <label class="group-label">Habarnomalar yuborish kanallari</label>
              
            <label class="toggle-switch-wrapper">
              <span>Telegram orqali (Bot eslatmalari)</span>
              <span class="toggle-switch">
                <input
                  v-model="profile.telegram_notifications"
                  type="checkbox"
                >
                <span class="toggle-slider" />
              </span>
            </label>

            <label class="toggle-switch-wrapper">
              <span>Email orqali (Pochta xabarlari)</span>
              <span class="toggle-switch">
                <input
                  v-model="profile.email_notifications"
                  type="checkbox"
                >
                <span class="toggle-slider" />
              </span>
            </label>

            <label class="toggle-switch-wrapper">
              <span>Dastur ichida (Tizim bildirishnomalari)</span>
              <span class="toggle-switch">
                <input
                  v-model="profile.in_app_notifications"
                  type="checkbox"
                >
                <span class="toggle-slider" />
              </span>
            </label>

            <label class="toggle-switch-wrapper">
              <span>Brauzer push (Browser notification)</span>
              <span class="toggle-switch">
                <input
                  v-model="profile.browser_notifications"
                  type="checkbox"
                >
                <span class="toggle-slider" />
              </span>
            </label>
            <button
              v-if="profile.browser_notifications"
              type="button"
              class="btn btn-primary"
              :disabled="saving"
              @click="enableBrowserPush"
            >
              Bu brauzerda pushni yoqish
            </button>
          </div>

          <button
            type="submit"
            class="btn btn-primary"
            :disabled="saving"
          >
            {{ saving ? 'Saqlanmoqda...' : 'Sozlamalarni saqlash' }}
          </button>
        </form>
      </div>

      <!-- TAB 3: Active Sessions -->
      <div
        v-if="activeTab === 'sessions'"
        class="tab-panel"
      >
        <h3 class="panel-title">
          Faol qurilmalar va tizim seanslari
        </h3>
        <p class="panel-subtitle">
          Sizning profilingizga ulangan faol brauzer va seanslar ro'yxati.
        </p>

        <div class="sessions-list">
          <div
            v-for="session in sessions"
            :key="session.id"
            :class="['session-card', { current: session.is_current }]"
          >
            <div class="session-info">
              <div class="session-meta">
                <span class="device-name">{{ getDeviceName(session.user_agent) }}</span>
                <span
                  v-if="session.is_current"
                  class="badge"
                >Joriy seans</span>
              </div>
              <span class="session-ip">IP: {{ session.ip_address }}</span>
              <span class="session-date">Faollik: {{ formatTime(session.last_activity) }}</span>
            </div>
            <button
              v-if="!session.is_current"
              class="btn btn-secondary btn-sm revoke-btn"
              @click="revokeSession(session.id)"
            >
              Tugatish
            </button>
          </div>
        </div>
      </div>
    </div>
    <Teleport to="body">
      <div
        v-if="showRevokeConfirm"
        class="custom-modal-overlay"
        @click="cancelRevoke"
      >
        <div
          class="custom-modal-card"
          @click.stop
        >
          <div class="custom-modal-icon">
            🔑
          </div>

          <h3 class="custom-modal-title">
            Seansni tugatish
          </h3>

          <p class="custom-modal-text">
            Ushbu qurilma seansini tizimdan chiqarmoqchimisiz?
          </p>

          <div class="custom-modal-actions">
            <button
              type="button"
              class="btn btn-secondary"
              @click="cancelRevoke"
            >
              Bekor qilish
            </button>

            <button
              type="button"
              class="btn btn-primary"
              @click="confirmRevokeSession"
            >
              Tugatish
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script>
import axios from 'axios'
import SkeletonCard from '../components/SkeletonCard.vue'
import { useToast } from '../composables/useToast'

export default {
  name: 'SettingsView',
  components: { 
    SkeletonCard 
  },
  data() {
    return {
      activeTab: 'profile',
      loading: false,
      saving: false,
      profile: {
        first_name: '',
        last_name: '',
        telegram_handle: '',
        telegram_chat_id: '',
        email: '',
        timezone: 'Asia/Tashkent',
        email_notifications: false,
        telegram_notifications: false,
        in_app_notifications: false,
        browser_notifications: false
      },
      sessions: [],
      showRevokeConfirm: false,
      sessionIdToRevoke: null
    }
  },
  mounted() {
    this.fetchData()
  },
  methods: {
    async enableBrowserPush() {
      const toast = useToast()
      if (!navigator.serviceWorker || !window.PushManager || !window.Notification) {
        toast.error('Bu brauzer push xabarlarini qo‘llamaydi.')
        return
      }
      this.saving = true
      try {
        if (await Notification.requestPermission() !== 'granted') {
          toast.error('Brauzer bildirishnomalariga ruxsat berilmadi.')
          return
        }
        const endpoint = '/api/v1/notifications/browser-push/'
        const { data } = await axios.get(endpoint)
        if (!data.public_key) {
          toast.error('Serverda brauzer push xizmati sozlanmagan.')
          return
        }
        await navigator.serviceWorker.register(`${import.meta.env.BASE_URL}push-worker.js`)
        const registration = await navigator.serviceWorker.ready
        let subscription = await registration.pushManager.getSubscription()
        if (!subscription) {
          const key = data.public_key.replace(/-/g, '+').replace(/_/g, '/')
          const applicationServerKey = Uint8Array.from(atob(key.padEnd(Math.ceil(key.length / 4) * 4, '=')), ch => ch.charCodeAt(0))
          subscription = await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey })
        }
        await axios.post(endpoint, subscription.toJSON())
        await axios.patch('/api/auth/profile/', { browser_notifications: true })
        toast.success('Bu brauzer uchun push yoqildi.')
      } catch (err) {
        console.error('Browser push setup failed:', err)
        toast.error('Brauzer pushni yoqib bo‘lmadi.')
      } finally {
        this.saving = false
      }
    },
    async fetchData() {
      this.loading = true
      try {
        // no headers
        const [profileRes, sessionsRes] = await Promise.all([
          axios.get('/api/auth/profile/'),
          axios.get('/api/auth/sessions/')
        ])
        this.profile = profileRes.data
        this.sessions = sessionsRes.data
      } catch (err) {
        console.error('Sozlamalarni yuklashda xatolik:', err)
        useToast().error('Ma’lumotlarni yuklashda xatolik yuz berdi.')
      } finally {
        this.loading = false
      }
    },
    async saveProfile() {
      this.saving = true
      const toast = useToast()
      try {
        // no headers
        const payload = {
          first_name: this.profile.first_name,
          last_name: this.profile.last_name,
          telegram_handle: this.profile.telegram_handle
        }
        await axios.patch('/api/auth/profile/', payload)
        toast.success('Profil ma’lumotlari muvaffaqiyatli saqlandi.')
      } catch (err) {
        console.error('Profilni saqlashda xatolik:', err)
        toast.error('Profilni saqlashda xatolik yuz berdi.')
      } finally {
        this.saving = false
      }
    },
    async saveNotifications() {
      this.saving = true
      const toast = useToast()
      try {
        // no headers
        const payload = {
          timezone: this.profile.timezone,
          email_notifications: this.profile.email_notifications,
          telegram_notifications: this.profile.telegram_notifications,
          in_app_notifications: this.profile.in_app_notifications,
          browser_notifications: this.profile.browser_notifications
        }
        await axios.patch('/api/auth/profile/', payload)
        toast.success('Bildirishnoma sozlamalari muvaffaqiyatli saqlandi.')
      } catch (err) {
        console.error('Sozlamalarni saqlashda xatolik:', err)
        toast.error('Sozlamalarni saqlashda xatolik yuz berdi.')
      } finally {
        this.saving = false
      }
    },
    revokeSession(sessionId) {
      this.sessionIdToRevoke = sessionId
      this.showRevokeConfirm = true
    },
    cancelRevoke() {
      this.showRevokeConfirm = false
      this.sessionIdToRevoke = null
    },
    async confirmRevokeSession() {
      if (!this.sessionIdToRevoke) return
      const sessionId = this.sessionIdToRevoke
      const toast = useToast()
      try {
        await axios.post('/api/auth/sessions/revoke/', { session_id: sessionId })
        toast.success('Seans muvaffaqiyatli tugatildi.')
        this.sessions = this.sessions.filter(s => s.id !== sessionId)
      } catch (err) {
        console.error('Seansni yopishda xatolik:', err)
        toast.error('Seansni yopishda xatolik yuz berdi.')
      } finally {
        this.cancelRevoke()
      }
    },
    getDeviceName(ua) {
      if (!ua) return 'Noma’lum qurilma'
      if (ua.includes('Windows')) return 'Windows PC'
      if (ua.includes('Macintosh')) return 'Macbook / macOS'
      if (ua.includes('iPhone')) return 'iPhone'
      if (ua.includes('Android')) return 'Android telefon'
      if (ua.includes('Linux')) return 'Linux PC'
      return 'Brauzer (Qurilma)'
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
.settings-container {
  display: flex;
  justify-content: center;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
}
.settings-content {
  width: 100%;
  max-width: 1200px;
}

.loading-state {
  padding: 1.5rem 0;
}

.settings-tabs {
  display: flex;
  gap: 1rem;
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.06);
  margin-bottom: 2rem;
  padding-bottom: 0.5rem;
  overflow-x: auto;
}

.tab-btn {
  background: transparent;
  border: none;
  font-size: 0.95rem;
  font-weight: 600;
  color: #94a3b8;
  padding: 0.6rem 1rem;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.tab-btn:hover {
  background: rgba(255,255,255,0.03);
  color: #f8fafc;
}

.tab-btn.active {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
}

.tab-panel {
  background: rgba(30, 41, 59, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.1);
}

.panel-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #f8fafc;
  margin: 0 0 1.2rem 0;
}

.panel-subtitle {
  font-size: 0.85rem;
  color: #94a3b8;
  margin: -0.8rem 0 1.5rem 0;
}

.settings-form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.2rem;
}

@media (max-width: 576px) {
  .grid-2 {
    grid-template-columns: 1fr;
  }
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.form-group label {
  font-size: 0.85rem;
  font-weight: 600;
  color: #cbd5e1;
}

.form-input {
  background: rgba(15, 23, 42, 0.35);
  border: 1px solid rgba(255, 255, 255, 0.07);
  color: #f8fafc;
  padding: 0.7rem 0.9rem;
  border-radius: 10px;
  font-size: 0.9rem;
  outline: none;
  transition: all 0.2s;
}

.form-input:focus {
  border-color: #38bdf8;
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15);
  background: rgba(15, 23, 42, 0.65);
}

.disabled-input {
  opacity: 0.6;
  cursor: not-allowed;
  background: rgba(255,255,255,0.02);
}

.select-input {
  cursor: pointer;
}

.select-input option {
  background: #1e293b;
  color: #f8fafc;
}

.field-help {
  font-size: 0.75rem;
  color: #64748b;
  margin: 0;
}

.mt-2 {
  margin-top: 0.4rem;
}

.checkboxes-group {
  gap: 0.8rem;
}

.group-label {
  margin-bottom: 0.2rem;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  cursor: pointer;
  font-size: 0.85rem;
  color: #cbd5e1;
  user-select: none;
}

.checkbox-label input {
  display: none;
}

.custom-checkbox {
  width: 18px;
  height: 18px;
  border-radius: 5px;
  border: 1.5px solid rgba(255, 255, 255, 0.2);
  display: inline-block;
  position: relative;
  transition: all 0.2s;
  flex-shrink: 0;
}

.checkbox-label:hover .custom-checkbox {
  border-color: #38bdf8;
}

.checkbox-label input:checked + .custom-checkbox {
  background: #38bdf8;
  border-color: #38bdf8;
}

.checkbox-label input:checked + .custom-checkbox::after {
  content: "✓";
  color: #0f172a;
  font-size: 0.75rem;
  font-weight: 700;
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -51%);
}

.sessions-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.session-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 12px;
  gap: 1rem;
}

.session-card.current {
  border-color: rgba(56, 189, 248, 0.25);
  background: rgba(56, 189, 248, 0.03);
}

.session-info {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 0;
}

.session-meta {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.device-name {
  font-weight: 700;
  font-size: 0.9rem;
  color: #f8fafc;
}

.session-card .badge {
  background: rgba(56, 189, 248, 0.15);
  color: #38bdf8;
  border: 1px solid rgba(56, 189, 248, 0.3);
  font-size: 0.7rem;
  padding: 0.1rem 0.4rem;
  border-radius: 9999px;
  font-weight: 600;
}

.session-ip {
  font-size: 0.8rem;
  color: #94a3b8;
}

.session-date {
  font-size: 0.75rem;
  color: #64748b;
}

.revoke-btn {
  flex-shrink: 0;
  border-color: rgba(239, 68, 68, 0.2);
  background: rgba(239, 68, 68, 0.05);
  color: #f87171;
}

.revoke-btn:hover {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
  border-color: rgba(239, 68, 68, 0.35);
}
</style>
