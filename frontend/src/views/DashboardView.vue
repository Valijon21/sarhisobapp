<template>
  <div class="dashboard-wrap">
    <!-- Header -->
    <header class="dashboard-header">
      <div class="logo-area">
        <h1 class="logo">Sarhisob</h1>
      </div>
      <div class="dashboard-navigation">
        <router-link to="/calendar" class="nav-link">Taqvim (Calendar)</router-link>
        <router-link to="/habits" class="nav-link">Odatlar (Habits)</router-link>
        <router-link to="/notes" class="nav-link">Eslatmalar (Notes)</router-link>
        <router-link to="/ai-assistant" class="nav-link">Yordamchi (AI Chat)</router-link>
        <router-link to="/search" class="nav-link">Qidiruv (Search)</router-link>
        <router-link to="/analytics" class="nav-link">Statistika (Analytics)</router-link>
      </div>

      <!-- Mobile hamburger toggle button -->
      <button class="mobile-nav-toggle" @click="mobileMenuOpen = !mobileMenuOpen" aria-label="Menu">
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
      </button>
    </header>

    <!-- Mobile Hamburger Menu Overlay -->
    <div class="mobile-nav-overlay" :class="{ visible: mobileMenuOpen }" @click.self="mobileMenuOpen = false">
      <nav class="mobile-navigation">
        <router-link to="/" class="mobile-nav-link" @click="mobileMenuOpen = false">Boshqaruv (Dashboard)</router-link>
        <router-link to="/calendar" class="mobile-nav-link" @click="mobileMenuOpen = false">Taqvim (Calendar)</router-link>
        <router-link to="/habits" class="mobile-nav-link" @click="mobileMenuOpen = false">Odatlar (Habits)</router-link>
        <router-link to="/notes" class="mobile-nav-link" @click="mobileMenuOpen = false">Eslatmalar (Notes)</router-link>
        <router-link to="/ai-assistant" class="mobile-nav-link" @click="mobileMenuOpen = false">Yordamchi (AI Chat)</router-link>
        <router-link to="/search" class="mobile-nav-link" @click="mobileMenuOpen = false">Qidiruv (Search)</router-link>
        <router-link to="/analytics" class="mobile-nav-link" @click="mobileMenuOpen = false">Statistika (Analytics)</router-link>
      </nav>
    </div>

    <!-- Main Body -->
    <main class="dashboard-body">
      <!-- Loading indicator -->
      <div v-if="loading" class="loading-overlay">
        <span class="spinner"></span> Yuklanmoqda...
      </div>

      <div v-else class="widgets-grid">

        <!-- Left Side: Analytics progress ring + Quick creation forms -->
        <section class="grid-col left-col">
          <!-- Daily Progress Widget -->
          <div class="widget-card stats-widget">
            <h3>Bugungi natija</h3>
            <div class="progress-container">
              <div class="progress-ring-box">
                <svg class="progress-ring" width="120" height="120">
                  <circle class="ring-bg" stroke="rgba(255,255,255,0.05)" stroke-width="8" fill="transparent" r="50" cx="60" cy="60" />
                  <circle class="ring-bar" stroke="url(#gradient)" stroke-width="8" :stroke-dasharray="ringStrokeDasharray" :stroke-dashoffset="ringStrokeDashoffset" fill="transparent" r="50" cx="60" cy="60" stroke-linecap="round" />
                  <defs>
                    <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stop-color="#38bdf8" />
                      <stop offset="100%" stop-color="#ec4899" />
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
                  <span class="dot blue"></span>
                  <span>Vazifalar: {{ completedTasksCount }}/{{ totalTasksCount }}</span>
                </div>
                <div class="breakdown-item">
                  <span class="dot pink"></span>
                  <span>Odatlar: {{ completedHabitsCount }}/{{ totalHabitsCount }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Quick Create Widget -->
          <div class="widget-card quick-create-card">
            <h3>Tezkor yaratish</h3>
            <div class="quick-toggles">
              <button :class="['toggle-tab', { active: quickTab === 'task' }]" @click="quickTab = 'task'">Vazifa</button>
              <button :class="['toggle-tab', { active: quickTab === 'reminder' }]" @click="quickTab = 'reminder'">Eslatma</button>
            </div>

            <!-- Quick Task Form -->
            <form v-if="quickTab === 'task'" @submit.prevent="submitQuickTask" class="quick-form">
              <input type="text" v-model="quickTask.title" required placeholder="Vazifa nomi..." class="quick-input" />
              <div class="quick-row">
                <input type="datetime-local" v-model="quickTask.due_at" class="quick-input" />
                <select v-model="quickTask.priority" class="quick-input select">
                  <option value="low">Pak past</option>
                  <option value="medium">O'rta</option>
                  <option value="high">Yuqori</option>
                  <option value="urgent">Kechiktirib bo'lmas</option>
                </select>
              </div>
              <button type="submit" class="btn btn-primary btn-block" :disabled="submitting">
                {{ submitting ? 'Qo‘shilmoqda...' : 'Vazifani qo‘shish' }}
              </button>
            </form>

            <!-- Quick Reminder Form -->
            <form v-else @submit.prevent="submitQuickReminder" class="quick-form">
              <input type="text" v-model="quickReminder.title" required placeholder="Eslatma sarlavhasi..." class="quick-input" />
              <input type="datetime-local" v-model="quickReminder.remind_at" required class="quick-input" />
              <button type="submit" class="btn btn-primary btn-block" :disabled="submitting">
                {{ submitting ? 'Qo‘shilmoqda...' : 'Eslatmani qo‘shish' }}
              </button>
            </form>
          </div>
        </section>

        <!-- Right Side: Lists column -->
        <section class="grid-col right-col">

          <!-- Overdue Tasks Banner -->
          <div v-if="overdue_tasks.length > 0" class="widget-card alert-card">
            <div class="alert-icon">⚠️</div>
            <div class="alert-info">
              <h4>Muddati o'tgan vazifalar!</h4>
              <p>Sizda {{ overdue_tasks.length }} ta kechiktirilgan bajarilmagan topshiriq mavjud.</p>
              <div class="overdue-mini-list">
                <div v-for="ot in overdue_tasks" :key="ot.id" class="overdue-item">
                  <span>{{ ot.title }}</span>
                  <button class="mini-check" @click="completeTask(ot.id)">&checkmark;</button>
                </div>
              </div>
            </div>
          </div>

          <!-- Next Reminder Banner -->
          <div v-if="next_reminder" class="widget-card reminder-card">
            <div class="rem-icon">⏰</div>
            <div class="rem-info">
              <span class="rem-label">Keyingi eslatma</span>
              <h4 class="rem-title">{{ next_reminder.title }}</h4>
              <span class="rem-time">{{ formatTime(next_reminder.remind_at) }} da</span>
            </div>
            <button class="btn btn-secondary btn-sm" @click="dismissReminder(next_reminder.id)">O'chirish</button>
          </div>

          <!-- Today's Tasks Widget -->
          <div class="widget-card list-widget">
            <div class="widget-header">
              <h3>Bugungi vazifalar</h3>
              <span class="count-badge">{{ tasks_today.length }}</span>
            </div>
            <div v-if="tasks_today.length === 0" class="empty-list-note">
              Bugunga vazifalar belgilanmagan. 🎉
            </div>
            <div v-else class="items-list">
              <div v-for="t in tasks_today" :key="t.id" class="list-item">
                <button class="item-checker" @click="completeTask(t.id)"></button>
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
            <div v-if="priority_tasks.length === 0" class="empty-list-note">
              Muhim topshiriqlar mavjud emas.
            </div>
            <div v-else class="items-list">
              <div v-for="t in priority_tasks" :key="t.id" class="list-item">
                <button class="item-checker" @click="completeTask(t.id)"></button>
                <div class="item-detail">
                  <span class="item-title">{{ t.title }}</span>
                  <span class="item-due" v-if="t.due_at">{{ formatOnlyTime(t.due_at) }}</span>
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
            <div v-if="habits_today.length === 0" class="empty-list-note">
              Odatlar qo'shilmagan.
            </div>
            <div v-else class="items-list">
              <div v-for="h in habits_today" :key="h.id" :class="['list-item', { completed: h.completed_today }]">
                <button :class="['item-checker', { active: h.completed_today }]" @click="toggleHabit(h)">
                  <span v-if="h.completed_today">&checkmark;</span>
                </button>
                <div class="item-detail">
                  <span class="item-title">{{ h.title }}</span>
                  <span class="item-streak">🔥 {{ h.streak_count }} kun</span>
                </div>
              </div>
            </div>
          </div>

        </section>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios';

export default {
  name: 'DashboardView',
  data() {
    return {
      mobileMenuOpen: false,
      loading: false,
      submitting: false,
      quickTab: 'task',
      tasks_today: [],
      overdue_tasks: [],
      priority_tasks: [],
      habits_today: [],
      next_reminder: null,
      quickTask: {
        title: '',
        due_at: '',
        priority: 'medium'
      },
      quickReminder: {
        title: '',
        remind_at: ''
      }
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
      const radius = 50;
      return 2 * Math.PI * radius;
    },
    ringStrokeDashoffset() {
      const percent = this.progressPercentage;
      const circumference = this.ringStrokeDasharray;
      return circumference - (percent / 100) * circumference;
    }
  },
  mounted() {
    this.fetchDashboardData();
  },
  methods: {
    async fetchDashboardData() {
      this.loading = true;
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        const response = await axios.get('/api/v1/dashboard/today/', { headers });

        this.tasks_today = response.data.tasks_today;
        this.overdue_tasks = response.data.overdue_tasks;
        this.priority_tasks = response.data.priority_tasks;
        this.habits_today = response.data.habits_today;
        this.next_reminder = response.data.next_reminder;
      } catch (err) {
        console.error('Daşboard ma’lumotlarini yuklashda xatolik:', err);
      } finally {
        this.loading = false;
      }
    },
    async completeTask(taskId) {
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        await axios.post(`/api/v1/tasks/${taskId}/complete/`, {}, { headers });
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Vazifani yakunlashda xatolik:', err);
      }
    },
    async toggleHabit(habit) {
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        const action = habit.completed_today ? 'uncomplete' : 'complete';
        await axios.post(`/api/v1/habits/${habit.id}/${action}/`, {}, { headers });
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Odat holatini almashtirishda xatolik:', err);
      }
    },
    async dismissReminder(reminderId) {
      if (!confirm("Ushbu eslatmani o'chirmoqchimisiz?")) return;
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        await axios.delete(`/api/v1/reminders/${reminderId}/`, { headers });
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Eslatmani o‘chirishda xatolik:', err);
      }
    },
    async submitQuickTask() {
      this.submitting = true;
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        const payload = {
          title: this.quickTask.title,
          priority: this.quickTask.priority,
          status: 'pending'
        };
        if (this.quickTask.due_at) {
          payload.due_at = new Date(this.quickTask.due_at).toISOString();
        }
        await axios.post('/api/v1/tasks/', payload, { headers });

        // Reset and refresh
        this.quickTask = { title: '', due_at: '', priority: 'medium' };
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Tezkor vazifa yaratishda xatolik:', err);
      } finally {
        this.submitting = false;
      }
    },
    async submitQuickReminder() {
      this.submitting = true;
      try {
        const token = localStorage.getItem('access_token') || localStorage.getItem('access');
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        const payload = {
          title: this.quickReminder.title,
          remind_at: new Date(this.quickReminder.remind_at).toISOString(),
          recurrence_type: 'one_time',
          status: 'pending'
        };
        await axios.post('/api/v1/reminders/', payload, { headers });

        // Reset and refresh
        this.quickReminder = { title: '', remind_at: '' };
        await this.fetchDashboardData();
      } catch (err) {
        console.error('Tezkor eslatma yaratishda xatolik:', err);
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
  padding: 2rem;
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
  align-items: center;
  gap: 2rem;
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
  font-size: 1.3rem;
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
  flex-direction: column;
  gap: 0.6rem;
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
  background: rgba(15, 23, 42, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #f8fafc;
  padding: 0.65rem 0.8rem;
  border-radius: 8px;
  font-size: 0.9rem;
  outline: none;
}

.quick-input:focus {
  border-color: #38bdf8;
}

.quick-row {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 0.8rem;
}

/* Alert Banner Widget (Overdue) */
.alert-card {
  background: rgba(239, 68, 68, 0.08);
  border-color: rgba(239, 68, 68, 0.25);
  display: flex;
  gap: 1.0rem;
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

.alert-info p {
  font-size: 0.85rem;
  color: #cbd5e1;
  margin-bottom: 0.8rem;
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

/* Reminder Card Widget */
.reminder-card {
  background: rgba(245, 158, 11, 0.06);
  border-color: rgba(245, 158, 11, 0.18);
  display: flex;
  align-items: center;
  gap: 1.0rem;
}

.rem-icon {
  font-size: 1.8rem;
}

.rem-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.rem-label {
  font-size: 0.725rem;
  color: #f59e0b;
  text-transform: uppercase;
  font-weight: 600;
}

.rem-title {
  font-size: 1.05rem;
  font-weight: 700;
}

.rem-time {
  font-size: 0.85rem;
  color: #cbd5e1;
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
