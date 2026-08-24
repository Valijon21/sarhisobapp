<template>
  <AppLayout badge="Boshqaruv">
    <!-- Main Body -->
    <main class="dashboard-body">
      <!-- Loading indicator -->
      <div
        v-if="loading"
        style="padding: 1.5rem 0;"
      >
        <div class="widgets-grid">
          <section class="grid-col left-col">
            <SkeletonCard :rows="3" />
            <SkeletonCard :rows="4" />
          </section>
          <section class="grid-col middle-col">
            <SkeletonCard :rows="5" />
          </section>
          <section class="grid-col right-col">
            <SkeletonCard :rows="5" />
          </section>
        </div>
      </div>

      <div
        v-else
        class="widgets-grid"
      >
        <!-- Left Side: Analytics progress ring + Quick creation forms -->
        <section class="grid-col left-col">
          <!-- Daily Progress Widget -->
          <div class="widget-card stats-widget">
            <h3>Bugungi natija</h3>
            <div class="progress-container">
              <div class="progress-ring-box">
                <svg
                  class="progress-ring"
                  width="160"
                  height="160"
                >
                  <circle
                    class="ring-bg"
                    stroke="rgba(255,255,255,0.05)"
                    stroke-width="10"
                    fill="transparent"
                    r="70"
                    cx="80"
                    cy="80"
                  />
                  <circle
                    class="ring-bar"
                    stroke="url(#gradient)"
                    stroke-width="10"
                    :stroke-dasharray="ringStrokeDasharray"
                    :stroke-dashoffset="ringStrokeDashoffset"
                    fill="transparent"
                    r="70"
                    cx="80"
                    cy="80"
                    stroke-linecap="round"
                  />
                  <defs>
                    <linearGradient
                      id="gradient"
                      x1="0%"
                      y1="0%"
                      x2="100%"
                      y2="100%"
                    >
                      <stop
                        offset="0%"
                        stop-color="#38bdf8"
                      />
                      <stop
                        offset="100%"
                        stop-color="#ec4899"
                      />
                    </linearGradient>
                  </defs>
                </svg>
                <div class="progress-text">
                  <span class="percentage">{{ progressPercentage }}%</span>
                  <span class="subtext">Bajarildi</span>
                </div>
              </div>
              <div class="stats-breakdown">
                <div class="breakdown-item">
                  <span class="dot blue" />
                  <span>Vazifalar: {{ completedTasksCount }}/{{ totalTasksCount }}</span>
                </div>
                <div class="breakdown-item">
                  <span class="dot pink" />
                  <span>Odatlar: {{ completedHabitsCount }}/{{ totalHabitsCount }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Quick Create Widget -->
          <div class="widget-card quick-create-card">
            <h3>Tezkor yaratish</h3>
            <div class="quick-toggles">
              <button
                :class="['toggle-tab', { active: quickTab === 'task' }]"
                @click="quickTab = 'task'"
              >
                Vazifa
              </button>
              <button
                :class="['toggle-tab', { active: quickTab === 'reminder' }]"
                @click="quickTab = 'reminder'"
              >
                Eslatma
              </button>
            </div>

            <!-- Quick Task Form -->
            <form
              v-if="quickTab === 'task'"
              class="quick-form"
              @submit.prevent="submitQuickTask"
            >
              <input
                v-model="quickTask.title"
                type="text"
                required
                placeholder="Vazifa nomi..."
                class="quick-input"
              >
              <div class="quick-row">
                <input
                  v-model="quickTask.due_at"
                  type="datetime-local"
                  class="quick-input"
                >
                <select
                  v-model="quickTask.priority"
                  class="quick-input select"
                >
                  <option value="low">
                    Pak past
                  </option>
                  <option value="medium">
                    O'rta
                  </option>
                  <option value="high">
                    Yuqori
                  </option>
                  <option value="urgent">
                    Kechiktirib bo'lmas
                  </option>
                </select>
              </div>
              <button
                type="submit"
                class="btn btn-primary btn-block"
                :disabled="submitting"
              >
                {{ submitting ? 'Qo‘shilmoqda...' : 'Vazifani qo‘shish' }}
              </button>
            </form>

            <!-- Quick Reminder Form -->
            <form
              v-else
              class="quick-form"
              @submit.prevent="submitQuickReminder"
            >
              <input
                v-model="quickReminder.title"
                type="text"
                required
                placeholder="Eslatma sarlavhasi..."
                class="quick-input"
              >
              <input
                v-model="quickReminder.remind_at"
                type="datetime-local"
                required
                :min="minDateTime"
                class="quick-input"
              >
              <button
                type="submit"
                class="btn btn-primary btn-block"
                :disabled="submitting"
              >
                {{ submitting ? 'Qo‘shilmoqda...' : 'Eslatmani qo‘shish' }}
              </button>
            </form>
          </div>
        </section>

        <!-- Right Side: Lists column -->
        <section class="grid-col right-col">
          <!-- Overdue Tasks Banner -->
          <div
            v-if="overdue_tasks.length > 0"
            class="widget-card alert-card"
          >
            <div class="alert-icon">
              ⚠️
            </div>
            <div class="alert-info">
              <h4>Muddati o'tgan vazifalar!</h4>
              <p>Sizda {{ overdue_tasks.length }} ta kechiktirilgan bajarilmagan topshiriq mavjud.</p>
              <div class="overdue-mini-list">
                <div
                  v-for="ot in overdue_tasks"
                  :key="ot.id"
                  class="overdue-item"
                >
                  <span>{{ ot.title }}</span>
                  <button
                    class="mini-check"
                    @click="completeTask(ot.id)"
                  >
                    &checkmark;
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Pending Reminders Widget -->
          <div
            v-if="reminders_today.length > 0"
            class="widget-card list-widget"
          >
            <div class="widget-header">
              <h3>Kutilayotgan eslatmalar</h3>
              <span class="count-badge pink">{{ reminders_today.length }}</span>
            </div>
            <div class="items-list">
              <div
                v-for="rem in reminders_today"
                :key="rem.id"
                class="list-item reminder-item"
              >
                <div class="rem-icon">
                  ⏰
                </div>
                <div class="rem-detail">
                  <div class="rem-main-info">
                    <span class="item-title">{{ rem.title }}</span>
                    <span class="item-due">{{ formatTime(rem.remind_at) }} da</span>
                  </div>
                  <div class="rem-meta">
                    <div
                      v-if="reminderCountdowns[rem.id]"
                      :class="['countdown-badge', { 'expired': reminderCountdowns[rem.id] === 'Vaqti keldi!' }]"
                    >
                      <span class="pulse-dot" />
                      {{ reminderCountdowns[rem.id] }}
                    </div>
                  </div>
                </div>
                <div class="rem-actions">
                  <button
                    class="btn-action complete-btn"
                    title="Bajarildi"
                    @click="completeReminder(rem.id)"
                  >
                    &checkmark;
                  </button>
                  <button
                    class="btn-action snooze-btn"
                    title="15 daqiqaga kechiktirish"
                    @click="snoozeReminder(rem.id)"
                  >
                    +15m
                  </button>
                  <button
                    class="btn-action delete-btn"
                    :class="{ 'confirming-delete': deletingReminderId === rem.id }"
                    :title="deletingReminderId === rem.id ? 'Tasdiqlash (O\'chirish)' : 'O\'chirish'"
                    @click="handleDeleteClick(rem.id)"
                  >
                    <span v-if="deletingReminderId === rem.id">✓</span>
                    <span v-else>&times;</span>
                  </button>
                </div>
              </div>
            </div>
          </div>


          <!-- Today's Tasks Widget -->
          <div class="widget-card list-widget">
            <div class="widget-header">
              <h3>Bugungi vazifalar</h3>
              <span class="count-badge">{{ tasks_today.length }}</span>
            </div>
            <div v-if="tasks_today.length === 0">
              <AppEmptyState
                type="tasks"
                title="Bugungi reja bo'sh"
                description="Bugunga birorta ham vazifa belgilamabsiz."
                compact
              />
            </div>
            <div
              v-else
              class="items-list"
            >
              <div
                v-for="t in tasks_today"
                :key="t.id"
                class="list-item"
              >
                <button
                  class="item-checker"
                  @click="completeTask(t.id)"
                />
                <div class="item-detail">
                  <span class="item-title">{{ t.title }}</span>
                  <span :class="['item-badge', t.priority]">{{ t.priority }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Priority Pending Tasks Widget -->
          <div class="widget-card list-widget">
            <div class="widget-header">
              <h3>Muhim kutilayotgan vazifalar</h3>
              <span class="count-badge pink">{{ priority_tasks.length }}</span>
            </div>
            <div v-if="priority_tasks.length === 0">
              <AppEmptyState
                type="tasks"
                title="Muhim vazifalar yo'q"
                description="Kutilayotgan muhim vazifalar mavjud emas."
                compact
              />
            </div>
            <div
              v-else
              class="items-list"
            >
              <div
                v-for="t in priority_tasks"
                :key="t.id"
                class="list-item"
              >
                <button
                  class="item-checker"
                  @click="completeTask(t.id)"
                />
                <div class="item-detail">
                  <span class="item-title">{{ t.title }}</span>
                  <span
                    v-if="t.due_at"
                    class="item-due"
                  >{{ formatOnlyTime(t.due_at) }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Today's Habits Widget -->
          <div class="widget-card list-widget">
            <div class="widget-header">
              <h3>Odatlar faolligi</h3>
              <span class="count-badge green">{{ habits_today.length }}</span>
            </div>
            <div v-if="habits_today.length === 0">
              <AppEmptyState
                type="habits"
                title="Odatlar mavjud emas"
                description="Faollikni kuzatish uchun bitta odat qo'shing."
                compact
              />
            </div>
            <div
              v-else
              class="items-list"
            >
              <div
                v-for="h in habits_today"
                :key="h.id"
                :class="['list-item', { completed: h.completed_today }]"
              >
                <button
                  :class="['item-checker', { active: h.completed_today }]"
                  @click="toggleHabit(h)"
                >
                  <span v-if="h.completed_today">&checkmark;</span>
                </button>
                <div class="item-detail">
                  <span class="item-title">{{ h.title }}</span>
                  <span class="item-streak"><span class="animated-flame">🔥</span> {{ h.streak_count }} kun</span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  </AppLayout>
</template>

<script>
import axios from 'axios';
import AppLayout from '../components/AppLayout.vue';
import SkeletonCard from '../components/SkeletonCard.vue';
import AppEmptyState from '../components/AppEmptyState.vue';
import { useToast } from '../composables/useToast';

export default {
  name: 'DashboardView',
  components: { AppLayout, SkeletonCard, AppEmptyState },
  data() {
    return {
      loading: false,
      submitting: false,
      quickTab: 'task',
      tasks_today: [],
      overdue_tasks: [],
      priority_tasks: [],
      habits_today: [],
      next_reminder: null,
      reminders_today: [],
      quickTask: {
        title: '',
        due_at: '',
        priority: 'medium'
      },
      quickReminder: {
        title: '',
        remind_at: ''
      },
      reminderCountdowns: {},
      countdownIntervalId: null,
      deletingReminderId: null
    };
  },
  computed: {
    totalTasksCount() {
      // Completed in the database today aren't returned by default endpoint,
      // but we can query overall tasks metrics or fallback.
      return this.tasks_today.length + this.overdue_tasks.length;
    },
    completedTasksCount() {
      return 0; // Completed targets are immediately removed from today's list
    },
    totalHabitsCount() {
      return this.habits_today.length;
    },
    completedHabitsCount() {
      return this.habits_today.filter(h => h.completed_today).length;
    },
    progressPercentage() {
      const total = this.totalTasksCount + this.totalHabitsCount;
      if (total === 0) return 0;
      const completed = this.completedTasksCount + this.completedHabitsCount;
      return Math.round((completed / total) * 100);
    },
    ringStrokeDasharray() {
      const radius = 70;
      return 2 * Math.PI * radius;
    },
    ringStrokeDashoffset() {
      const percent = this.progressPercentage;
      const circumference = this.ringStrokeDasharray;
      return circumference - (percent / 100) * circumference;
    },
    minDateTime() {
      const now = new Date();
      const yyyy = now.getFullYear();
      const mm = String(now.getMonth() + 1).padStart(2, '0');
      const dd = String(now.getDate()).padStart(2, '0');
      const hh = String(now.getHours()).padStart(2, '0');
      const min = String(now.getMinutes()).padStart(2, '0');
      return `${yyyy}-${mm}-${dd}T${hh}:${min}`;
    }
  },
  mounted() {
    this.fetchDashboardData();
  },
  beforeUnmount() {
    this.stopReminderCountdown();
  },
  methods: {
    async fetchDashboardData() {
      this.loading = true;
      try {
        const response = await axios.get('/api/v1/dashboard/today/');

        this.tasks_today = response.data.tasks_today;
        this.overdue_tasks = response.data.overdue_tasks;
        this.priority_tasks = response.data.priority_tasks;
        this.habits_today = response.data.habits_today;
        this.next_reminder = response.data.next_reminder;
        this.reminders_today = response.data.reminders_today || [];
        this.startReminderCountdown();
      } catch (err) {
        console.error('Daşboard ma’lumotlarini yuklashda xatolik:', err);
      } finally {
        this.loading = false;
      }
    },
    async completeTask(taskId) {
      const toast = useToast();
      try {
        await axios.post(`/api/v1/tasks/${taskId}/complete/`, {});
        toast.success("Vazifa muvaffaqiyatli yakunlandi!");
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Vazifani yakunlashda xatolik:', err);
        toast.error("Vazifani yakunlashda xatolik yuz berdi.");
      }
    },
    playReminderAlarm() {
      try {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) return;
        
        const ctx = new AudioContext();
        const now = ctx.currentTime;
        
        // Beautiful 3-note melody: G5 (784Hz) -> C6 (1047Hz) -> E6 (1319Hz)
        const notes = [784, 1046.5, 1318.5];
        const delays = [0, 0.15, 0.3];
        
        notes.forEach((freq, idx) => {
          const osc = ctx.createOscillator();
          const gainNode = ctx.createGain();
          
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now + delays[idx]);
          
          gainNode.gain.setValueAtTime(0, now + delays[idx]);
          gainNode.gain.linearRampToValueAtTime(0.12, now + delays[idx] + 0.03); // attack
          gainNode.gain.exponentialRampToValueAtTime(0.001, now + delays[idx] + 0.5); // decay
          
          osc.connect(gainNode);
          gainNode.connect(ctx.destination);
          
          osc.start(now + delays[idx]);
          osc.stop(now + delays[idx] + 0.6);
        });
      } catch (err) {
        console.warn('Audio synthesis failed:', err);
      }
    },
    startReminderCountdown() {
      this.stopReminderCountdown();
      
      const updateCountdowns = () => {
        const now = new Date();
        const newCountdowns = {};
        let alarmTriggered = false;
        
        this.reminders_today.forEach(reminder => {
          const remindTime = new Date(reminder.remind_at);
          const diff = remindTime - now;
          
          if (diff <= 0) {
            newCountdowns[reminder.id] = "Vaqti keldi!";
            if (!reminder.alarmFired) {
              reminder.alarmFired = true;
              alarmTriggered = true;
              
              useToast().info(`Eslatma vaqti bo'ldi: ${reminder.title}`);
              this.playReminderAlarm();
              this.completeReminderSilent(reminder.id);
            }
          } else {
            const hours = Math.floor(diff / (1000 * 60 * 60));
            const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((diff % (1000 * 60)) / 1000);
            
            let text = '';
            if (hours > 0) text += `${hours}s `;
            if (minutes > 0 || hours > 0) text += `${minutes}m `;
            text += `${seconds}s`;
            newCountdowns[reminder.id] = text;
          }
        });
        
        this.reminderCountdowns = newCountdowns;
        
        if (alarmTriggered) {
          setTimeout(() => {
            this.fetchDashboardData();
          }, 2000);
        }
      };
      
      updateCountdowns();
      this.countdownIntervalId = setInterval(updateCountdowns, 1000);
    },
    stopReminderCountdown() {
      if (this.countdownIntervalId) {
        clearInterval(this.countdownIntervalId);
        this.countdownIntervalId = null;
      }
    },
    async toggleHabit(habit) {
      const toast = useToast();
      try {
        const action = habit.completed_today ? 'uncomplete' : 'complete';
        await axios.post(`/api/v1/habits/${habit.id}/${action}/`, {});
        if (action === 'complete') {
          toast.success("Odat muvaffaqiyatli bajarildi!");
        } else {
          toast.info("Odat bekor qilindi.");
        }
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Odat holatini almashtirishda xatolik:', err);
        toast.error("Odat holatini almashtirishda xatolik yuz berdi.");
      }
    },
    async completeReminder(reminderId) {
      const toast = useToast();
      try {
        await axios.post(`/api/v1/reminders/${reminderId}/complete/`, {});
        toast.success("Eslatma bajarilgan deb belgilandi.");
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Eslatmani bajarishda xatolik:', err);
        toast.error("Eslatmani bajarilgan deb belgilashda xatolik yuz berdi.");
      }
    },
    async completeReminderSilent(reminderId) {
      try {
        await axios.post(`/api/v1/reminders/${reminderId}/complete/`, {});
      } catch (err) {
        console.error('Eslatmani yopiq tarzda bajarishda xatolik:', err);
      }
    },
    async snoozeReminder(reminderId) {
      const toast = useToast();
      try {
        await axios.post(`/api/v1/reminders/${reminderId}/snooze/`, { duration_minutes: 15 });
        toast.success("Eslatma 15 daqiqaga kechiktirildi.");
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Eslatmani kechiktirishda xatolik:', err);
        toast.error("Eslatmani kechiktirishda xatolik yuz berdi.");
      }
    },
    handleDeleteClick(reminderId) {
      if (this.deletingReminderId === reminderId) {
        this.deleteReminder(reminderId);
        this.deletingReminderId = null;
      } else {
        this.deletingReminderId = reminderId;
        // Auto-reset after 3 seconds
        setTimeout(() => {
          if (this.deletingReminderId === reminderId) {
            this.deletingReminderId = null;
          }
        }, 3000);
      }
    },
    async deleteReminder(reminderId) {
      const toast = useToast();
      try {
        await axios.delete(`/api/v1/reminders/${reminderId}/`);
        toast.success("Eslatma muvaffaqiyatli o'chirildi.");
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Eslatmani o‘chirishda xatolik:', err);
        toast.error("Eslatmani o'chirishda xatolik yuz berdi.");
      }
    },
    async submitQuickTask() {
      this.submitting = true;
      const toast = useToast();
      try {
        const payload = {
          title: this.quickTask.title,
          priority: this.quickTask.priority,
          status: 'pending'
        };
        if (this.quickTask.due_at) {
          const localTaskArr = this.quickTask.due_at.split(/[-T:]/);
          if (localTaskArr.length >= 5) {
            const year = parseInt(localTaskArr[0], 10);
            const month = parseInt(localTaskArr[1], 10) - 1;
            const day = parseInt(localTaskArr[2], 10);
            const hour = parseInt(localTaskArr[3], 10);
            const minute = parseInt(localTaskArr[4], 10);
            payload.due_at = new Date(year, month, day, hour, minute).toISOString();
          } else {
            payload.due_at = new Date(this.quickTask.due_at).toISOString();
          }
        }
        await axios.post('/api/v1/tasks/', payload);
        toast.success("Yangi vazifa muvaffaqiyatli qo'shildi!");
 
        // Reset and refresh
        this.quickTask = { title: '', due_at: '', priority: 'medium' };
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Tezkor vazifa yaratishda xatolik:', err);
        const errMsg = err.response?.data?.due_at?.[0] || 
                       err.response?.data?.title?.[0] || 
                       err.response?.data?.non_field_errors?.[0] || 
                       "Vazifa yaratishda xatolik yuz berdi.";
        toast.error(errMsg);
      } finally {
        this.submitting = false;
      }
    },
    async submitQuickReminder() {
      this.submitting = true;
      const toast = useToast();
      try {
        let remindAtIso = '';
        if (this.quickReminder.remind_at) {
          const localDateArr = this.quickReminder.remind_at.split(/[-T:]/);
          if (localDateArr.length >= 5) {
            const year = parseInt(localDateArr[0], 10);
            const month = parseInt(localDateArr[1], 10) - 1;
            const day = parseInt(localDateArr[2], 10);
            const hour = parseInt(localDateArr[3], 10);
            const minute = parseInt(localDateArr[4], 10);
            remindAtIso = new Date(year, month, day, hour, minute).toISOString();
          } else {
            remindAtIso = new Date(this.quickReminder.remind_at).toISOString();
          }
        }

        const payload = {
          title: this.quickReminder.title,
          remind_at: remindAtIso,
          recurrence_type: 'one_time',
          status: 'pending'
        };
        await axios.post('/api/v1/reminders/', payload);
        toast.success("Yangi eslatma muvaffaqiyatli qo'shildi!");
 
        // Reset and refresh
        this.quickReminder = { title: '', remind_at: '' };
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Tezkor eslatma yaratishda xatolik:', err);
        const errMsg = err.response?.data?.remind_at?.[0] || 
                       err.response?.data?.title?.[0] || 
                       err.response?.data?.non_field_errors?.[0] || 
                       "Eslatma yaratishda xatolik yuz berdi.";
        toast.error(errMsg);
      } finally {
        this.submitting = false;
      }
    },
    formatTime(dateStr) {
      if (!dateStr) return '';
      const d = new Date(dateStr);
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    },
    formatOnlyTime(dateStr) {
      if (!dateStr) return '';
      const d = new Date(dateStr);
      return d.toLocaleDateString([], { month: 'short', day: 'numeric' }) + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    }
  }
};
</script>

<style scoped>
.dashboard-wrap {
  min-height: 90vh;
  margin: 1.5rem auto;
  max-width: 1200px;
  background: rgba(30, 41, 59, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 20px;
  backdrop-filter: blur(12px);
  color: #f8fafc;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 2.0rem;
  background: rgba(15, 23, 42, 0.5);
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.08);
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.logo {
  font-size: 1.8rem;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.badge {
  background: rgba(129, 140, 248, 0.2);
  border: 1px solid rgba(129, 140, 248, 0.4);
  color: #a5b4fc;
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 500;
}

.dashboard-navigation {
  display: flex;
  gap: 1.5rem;
}

.nav-link {
  text-decoration: none;
  font-size: 0.95rem;
  color: #cbd5e1;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.06);
  transition: all 0.2s;
}

.nav-link:hover {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
  border-color: #38bdf8;
}

.dashboard-body {
  position: relative;
  flex: 1;
  padding: 1.5rem 2.0rem;
  background: rgba(15, 23, 42, 0.15);
  overflow-y: auto;
}

.widgets-grid {
  display: grid;
  grid-template-columns: 1fr 1.6fr;
  gap: 2rem;
}

.grid-col {
  display: flex;
  flex-direction: column;
  gap: 1.8rem;
}

/* Common Widget Styles */
.widget-card {
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 16px;
  padding: 1.5rem;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.widget-card h3 {
  font-size: 1.15rem;
  font-weight: 700;
  color: #94a3b8;
  margin-bottom: 1rem;
}

/* Today Progress Ring Widget */
.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1.5rem;
  text-align: center;
}

.progress-ring-box {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.ring-bar {
  transition: stroke-dashoffset 0.35s;
  transform: rotate(-90deg);
  transform-origin: 50% 50%;
}

.progress-text {
  position: absolute;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.percentage {
  font-size: 1.6rem;
  font-weight: 800;
  color: #f8fafc;
}

.subtext {
  font-size: 0.65rem;
  color: #94a3b8;
  text-transform: uppercase;
  font-weight: 600;
}

.stats-breakdown {
  display: flex;
  flex-direction: row;
  justify-content: center;
  flex-wrap: wrap;
  gap: 1.2rem;
  margin-top: 0.5rem;
}

.breakdown-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.9rem;
  font-weight: 500;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot.blue { background: #38bdf8; }
.dot.pink { background: #ec4899; }

/* Quick Create Widget */
.quick-toggles {
  display: flex;
  background: rgba(255,255,255,0.03);
  padding: 0.2rem;
  border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.05);
  margin-bottom: 1.2rem;
}

.toggle-tab {
  flex: 1;
  background: transparent;
  border: none;
  color: #94a3b8;
  padding: 0.4rem 0rem;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.toggle-tab.active {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: #0f172a;
}

.quick-form {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}

.quick-input {
  background: rgba(15, 23, 42, 0.35);
  border: 1px solid rgba(255, 255, 255, 0.07);
  color: #f8fafc;
  padding: 0.7rem 0.9rem;
  border-radius: 10px;
  font-size: 0.9rem;
  outline: none;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

.quick-input:focus {
  border-color: #38bdf8;
  background: rgba(15, 23, 42, 0.6);
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15);
}

.quick-row {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 0.8rem;
}

/* Alert Banner Widget (Overdue) */
.alert-card {
  background: rgba(239, 68, 68, 0.06);
  border: 1px solid rgba(239, 68, 68, 0.22);
  display: flex;
  gap: 1.0rem;
  box-shadow: 0 0 15px rgba(239, 68, 68, 0.12);
  animation: alert-pulse 2s infinite ease-in-out;
}

@keyframes alert-pulse {
  0%, 100% {
    border-color: rgba(239, 68, 68, 0.22);
    box-shadow: 0 0 15px rgba(239, 68, 68, 0.12);
  }
  50% {
    border-color: rgba(239, 68, 68, 0.5);
    box-shadow: 0 0 25px rgba(239, 68, 68, 0.28), inset 0 0 10px rgba(239, 68, 68, 0.05);
  }
}

.alert-icon {
  font-size: 1.8rem;
}

.alert-info h4 {
  font-size: 1.05rem;
  font-weight: 700;
  color: #ef4444;
  margin-bottom: 0.2rem;
}

/* Reminder section countdown design */
.countdown-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
  padding: 0.25rem 0.6rem;
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid rgba(245, 158, 11, 0.2);
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
  color: #f59e0b;
}

.pulse-dot {
  width: 6px;
  height: 6px;
  background-color: #f59e0b;
  border-radius: 50%;
  display: inline-block;
  animation: dot-pulse 1.5s infinite ease-in-out;
}

@keyframes dot-pulse {
  0%, 100% { transform: scale(0.85); opacity: 0.6; }
  50% { transform: scale(1.3); opacity: 1; }
}

/* Flame dance animations */
.animated-flame {
  display: inline-block;
  animation: flame-dance 1.4s infinite ease-in-out;
}

@keyframes flame-dance {
  0%, 100% {
    transform: scale(1) translateY(0);
    filter: drop-shadow(0 0 1px rgba(249, 115, 22, 0.3));
  }
  50% {
    transform: scale(1.22) translateY(-2px) rotate(-3deg);
    filter: drop-shadow(0 0 6px rgba(249, 115, 22, 0.85));
  }
}

.overdue-mini-list {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.overdue-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(239, 68, 68, 0.1);
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
}

.mini-check {
  background: #ef4444;
  color: #f8fafc;
  border: none;
  font-size: 0.8rem;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  cursor: pointer;
}

/* Reminder List Items style */
.reminder-item {
  border-left: 3px solid #ec4899;
}

.rem-icon {
  font-size: 1.4rem;
}

.rem-detail {
  display: flex;
  flex: 1;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}

.rem-main-info {
  display: flex;
  flex-direction: column;
  text-align: left;
}

.rem-meta {
  display: flex;
  align-items: center;
}

.rem-actions {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}

.btn-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: none;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s ease;
}

.complete-btn {
  background: rgba(16, 185, 129, 0.15);
  color: #34d399;
}

.complete-btn:hover {
  background: #10b981;
  color: #ffffff;
}

.snooze-btn {
  background: rgba(56, 189, 248, 0.15);
  color: #38bdf8;
  font-size: 0.75rem;
}

.snooze-btn:hover {
  background: #0284c7;
  color: #ffffff;
}

.delete-btn {
  background: rgba(239, 68, 68, 0.15);
  color: #f87171;
  font-size: 1.1rem;
}

.delete-btn:hover {
  background: #ef4444;
  color: #ffffff;
}

.delete-btn.confirming-delete {
  background: #ef4444;
  color: #ffffff;
  font-size: 0.9rem;
}

.countdown-badge.expired {
  background: rgba(239, 68, 68, 0.1);
  border-color: rgba(239, 68, 68, 0.2);
  color: #f87171;
}

.countdown-badge.expired .pulse-dot {
  background-color: #ef4444;
}

/* Lists and Items style */
.list-widget {
  padding: 1.2rem 1.5rem;
}

.widget-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.0rem;
}

.widget-header h3 {
  margin-bottom: 0px;
}

.count-badge {
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.1);
  font-size: 0.75rem;
  padding: 0.15rem 0.5rem;
  border-radius: 10px;
  font-weight: 700;
}

.count-badge.pink {
  background: rgba(236, 72, 153, 0.15);
  border-color: rgba(236, 72, 153, 0.25);
  color: #f472b6;
}

.count-badge.green {
  background: rgba(16, 185, 129, 0.15);
  border-color: rgba(16, 185, 129, 0.25);
  color: #34d399;
}

.empty-list-note {
  font-size: 0.85rem;
  color: #64748b;
  padding: 1rem 0;
  text-align: center;
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.list-item {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  background: rgba(255,255,255,0.02);
  border: 1px solid rgba(255,255,255,0.04);
  padding: 0.65rem 0.8rem;
  border-radius: 8px;
  transition: background-color 0.2s;
}

.list-item:hover {
  background: rgba(255,255,255,0.05);
}

.list-item.completed {
  opacity: 0.55;
}

.item-checker {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: transparent;
  border: 2px solid rgba(255,255,255,0.2);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0f172a;
  font-size: 0.75rem;
  font-weight: 800;
  transition: all 0.2s;
}

.item-checker:hover {
  border-color: #38bdf8;
}

.item-checker.active {
  background: #10b981;
  border-color: #10b981;
}

.item-detail {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex: 1;
  min-width: 0;
  gap: 0.8rem;
}

.item-title {
  font-size: 0.925rem;
  font-weight: 500;
  text-align: left;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  word-break: break-word;
}

.completed .item-title {
  text-decoration: line-through;
}

.item-badge {
  font-size: 0.65rem;
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  font-weight: 700;
  text-transform: uppercase;
}

.item-badge.low { background: rgba(56, 189, 248, 0.12); color: #38bdf8; }
.item-badge.medium { background: rgba(255, 255, 255, 0.05); color: #cbd5e1; }
.item-badge.high { background: rgba(245, 158, 11, 0.12); color: #f59e0b; }
.item-badge.urgent { background: rgba(239, 68, 68, 0.15); color: #f87171; }

.item-due {
  font-size: 0.75rem;
  color: #38bdf8;
  font-weight: 600;
}

.item-streak {
  font-size: 0.75rem;
  color: #f59e0b;
  font-weight: 700;
}

.loading-overlay {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 250px;
  font-weight: 500;
}

.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid rgba(255, 255, 255, 0.2);
  border-top-color: #38bdf8;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-right: 0.5rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.btn {
  padding: 0.5rem 1rem;
  border-radius: 6px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: opacity 0.15s;
}

.btn-primary {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: #0f172a;
}

.btn-secondary {
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.08);
  color: #cbd5e1;
}

.btn-block {
  width: 100%;
}

.btn-sm {
  padding: 0.35rem 0.7rem;
  font-size: 0.75rem;
}

/* Mobile Navigation Hamburger button */
.mobile-nav-toggle {
  display: none;
  flex-direction: column;
  justify-content: space-between;
  width: 24px;
  height: 18px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0;
  z-index: 110;
}
.hamburger-bar {
  width: 100%;
  height: 2px;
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

/* Mobile overlay drawer style */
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
}
.mobile-nav-link:hover, .mobile-nav-link.router-link-active, .mobile-nav-link.router-link-exact-active {
  color: #38bdf8;
  border-color: rgba(56, 189, 248, 0.3);
  background: rgba(56, 189, 248, 0.08);
  box-shadow: 0 0 15px rgba(56, 189, 248, 0.1);
  transform: translateY(-2px);
}

/* Responsive Design Breakpoints */
@media (max-width: 1024px) {
  .dashboard-wrap {
    margin: 1rem;
    max-width: 100%;
  }
}

@media (max-width: 900px) {
  .dashboard-header {
    padding: 1.2rem 1.5rem;
  }
  .dashboard-navigation {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .dashboard-body {
    padding: 1rem;
  }
  .widgets-grid {
    grid-template-columns: 1fr;
    gap: 1.25rem;
  }
  .progress-container {
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 1.25rem;
  }
  .dashboard-wrap {
    margin: 0;
    min-height: 100dvh;
    border-radius: 0;
    border: none;
  }
}

@media (max-width: 480px) {
  .widget-card {
    padding: 1rem;
  }
  .quick-row {
    grid-template-columns: 1fr;
    gap: 0.6rem;
  }
  .progress-container {
    flex-direction: column;
    gap: 1rem;
  }
}
</style>
