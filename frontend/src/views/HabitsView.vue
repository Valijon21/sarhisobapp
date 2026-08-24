<template>
  <AppLayout badge="Odatlar">
    <div
      class="habits-actions-bar"
      style="display: flex; justify-content: flex-end; margin-bottom: 1.25rem; margin-top: 1rem;"
    >
      <button
        class="btn btn-primary"
        @click="openCreateModal"
      >
        Yangi odat +
      </button>
    </div>

    <!-- Habits Content -->
    <main class="habits-body">
      <!-- Habit Contribution Heatmap -->
      <HabitHeatmap />

      <!-- Stats Summary -->
      <section class="stats-grid">
        <div class="stat-card">
          <span class="stat-label">Barcha odatlar</span>
          <span class="stat-value">{{ habits.length }} ta</span>
        </div>
        <div class="stat-card">
          <span class="stat-label">Bugun bajarilgan</span>
          <span class="stat-value">{{ completedTodayCount }} ta</span>
        </div>
        <div class="stat-card">
          <span class="stat-label">Eng yuqori natija</span>
          <span class="stat-value">🔥 {{ maxStreak }} kun</span>
        </div>
        <div class="stat-card">
          <span class="stat-label">Bajarish ko'rsatkichi</span>
          <span class="stat-value">{{ completionRate }}%</span>
        </div>
      </section>

      <!-- Loading and Empty States -->
      <div
        v-if="loading"
        style="padding: 1.5rem 0;"
      >
        <SkeletonList
          :rows="5"
          :has-avatar="false"
          :has-subtitle="true"
          :has-action="true"
        />
      </div>

      <div
        v-else-if="habits.length === 0"
        class="empty-state-container"
      >
        <AppEmptyState
          type="habits"
          title="Odatlar yaratilmagan"
          description="Kunlik yoki haftalik foydali odatlarni qo'shing va o'z faollik ko'rsatkichlaringizni kuzatib boring!"
          action-label="Birinchi odatni qo'shish"
          @action="openCreateModal"
        />
      </div>

      <!-- Habits Lists -->
      <div
        v-else
        class="lists-wrapper"
      >
        <!-- Section: Active Goals -->
        <div class="list-section">
          <h2 class="section-title">
            Bugun kutilayotgan odatlar
          </h2>
          <div class="habits-grid">
            <div
              v-for="habit in pendingHabits"
              :key="habit.id"
              class="habit-card pending"
            >
              <div class="habit-info">
                <div class="habit-meta">
                  <span
                    class="recurrence-badge"
                    :class="habit.recurrence_type"
                  >
                    {{ habit.recurrence_type === 'daily' ? 'Kunlik' : 'Haftalik' }}
                  </span>
                  <span
                    v-if="habit.streak_count > 0"
                    class="streak-badge"
                  >
                    🔥 {{ habit.streak_count }} kunlik streak
                  </span>
                </div>
                <h3 class="habit-title">
                  {{ habit.title }}
                </h3>
                <p
                  v-if="habit.description"
                  class="habit-desc"
                >
                  {{ habit.description }}
                </p>
              </div>
              <div class="habit-actions">
                <button
                  class="circle-check-btn"
                  @click="toggleCompletion(habit)"
                >
                  <span class="check-icon" />
                </button>
                <div class="actions-group">
                  <button
                    class="action-link edit"
                    @click="openEditModal(habit)"
                  >
                    Tahrirlash
                  </button>
                </div>
              </div>
            </div>
          </div>
          <div
            v-if="pendingHabits.length === 0"
            class="mini-empty"
          >
            Bugun bajarilishi kerak bo'lgan barcha odatlar bajarildi! Kelasi kunda ko'rishguncha. ✨
          </div>
        </div>

        <!-- Section: Completed Goals -->
        <div class="list-section">
          <h2 class="section-title">
            Bugun bajarilgan odatlar
          </h2>
          <div class="habits-grid">
            <div
              v-for="habit in completedHabits"
              :key="habit.id"
              class="habit-card completed"
            >
              <div class="habit-info">
                <div class="habit-meta">
                  <span
                    class="recurrence-badge"
                    :class="habit.recurrence_type"
                  >
                    {{ habit.recurrence_type === 'daily' ? 'Kunlik' : 'Haftalik' }}
                  </span>
                  <span class="streak-badge">
                    🔥 {{ habit.streak_count }} kunlik streak
                  </span>
                </div>
                <h3 class="habit-title">
                  {{ habit.title }}
                </h3>
                <p
                  v-if="habit.description"
                  class="habit-desc"
                >
                  {{ habit.description }}
                </p>
              </div>
              <div class="habit-actions">
                <button
                  class="circle-check-btn active"
                  @click="toggleCompletion(habit)"
                >
                  <span class="check-icon">&checkmark;</span>
                </button>
                <div class="actions-group">
                  <button
                    class="action-link edit"
                    @click="openEditModal(habit)"
                  >
                    Tahrirlash
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- Modal Dialog -->
    <div
      v-if="showModal"
      class="modal-backdrop"
      @click="closeModal"
    >
      <div
        class="modal-dialog"
        @click.stop
      >
        <div class="modal-header">
          <h3>{{ editingHabit ? 'Odatni tahrirlash' : 'Yangi odat yaratish' }}</h3>
          <button
            class="close-btn"
            @click="closeModal"
          >
            &times;
          </button>
        </div>
        <form
          class="modal-form"
          @submit.prevent="saveHabit"
        >
          <div class="form-group">
            <label>Nomi</label>
            <input
              v-model="form.title"
              type="text"
              required
              placeholder="Masalan: Kitob o'qish, Sport yoki Suv ichish"
              class="input-field"
            >
          </div>
          <div class="form-group">
            <label>Tavsifi</label>
            <textarea
              v-model="form.description"
              placeholder="Kunlik maqsad yoki qoidalar..."
              class="input-field textarea"
            />
          </div>

          <div class="form-row">
            <div class="form-group">
              <label>Takroriylik</label>
              <select
                v-model="form.recurrence_type"
                class="input-field select"
              >
                <option value="daily">
                  Har kuni (Daily)
                </option>
                <option value="weekly">
                  Har hafta (Weekly)
                </option>
              </select>
            </div>

            <div class="form-group checkbox-group self-end">
              <label class="checkbox-label">
                <input
                  v-model="form.has_reminder"
                  type="checkbox"
                >
                <span>Eslatma qo'shish</span>
              </label>
            </div>
          </div>

          <!-- Optional Reminder Hour/Minute picker -->
          <div
            v-if="form.has_reminder"
            class="form-group"
          >
            <label>Eslatish vaqti (Har kuni ushbu vaqtda)</label>
            <input
              v-model="form.reminder_time"
              type="time"
              required
              class="input-field"
            >
          </div>

          <div class="modal-actions">
            <button
              v-if="editingHabit"
              type="button"
              class="btn btn-danger"
              :class="{ 'confirm-mode': confirmDelete }"
              @click="deleteHabit"
            >
              {{ confirmDelete ? 'Rostdan ham o\'chirishmi?' : 'O\'chirish' }}
            </button>
            <button
              type="button"
              class="btn btn-secondary"
              @click="closeModal"
            >
              Bekor qilish
            </button>
            <button
              type="submit"
              class="btn btn-primary"
              :disabled="saving"
            >
              {{ saving ? 'Saqlanmoqda...' : 'Saqlash' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </AppLayout>
</template>

<script>
import axios from 'axios';
import AppLayout from '../components/AppLayout.vue'
import SkeletonList from '../components/SkeletonList.vue'
import AppEmptyState from '../components/AppEmptyState.vue'
import HabitHeatmap from '../components/HabitHeatmap.vue'
import { useToast } from '../composables/useToast'

export default {
  name: 'HabitsView',
  components: { AppLayout, SkeletonList, AppEmptyState, HabitHeatmap },

  data() {
    return {
      mobileMenuOpen: false,
      habits: [],
      loading: false,
      saving: false,
      showModal: false,
      editingHabit: null,
      confirmDelete: false,
      form: {
        title: '',
        description: '',
        recurrence_type: 'daily',
        has_reminder: false,
        reminder_time: '08:00'
      }
    };
  },
  computed: {
    pendingHabits() {
      return this.habits.filter(h => !h.completed_today);
    },
    completedHabits() {
      return this.habits.filter(h => h.completed_today);
    },
    completedTodayCount() {
      return this.completedHabits.length;
    },
    maxStreak() {
      if (this.habits.length === 0) return 0;
      return Math.max(...this.habits.map(h => h.streak_count));
    },
    completionRate() {
      if (this.habits.length === 0) return 0;
      return Math.round((this.completedTodayCount / this.habits.length) * 100);
    }
  },
  mounted() {
    this.fetchHabits();
  },
  methods: {
    async fetchHabits() {
      this.loading = true;
      try {
        // no headers
        // no headers
        const response = await axios.get('/api/v1/habits/');
        this.habits = response.data;
      } catch (err) {
        console.error('Odatlarni yuklashda xatolik:', err);
      } finally {
        this.loading = false;
      }
    },
    async toggleCompletion(habit) {
      const toast = useToast();
      try {
        // no headers
        // no headers
        const urlPath = habit.completed_today ? 'uncomplete' : 'complete';

        await axios.post(`/api/v1/habits/${habit.id}/${urlPath}/`, {});
        if (urlPath === 'complete') {
          toast.success("Odat muvaffaqiyatli bajarildi!");
        } else {
          toast.info("Odat bekor qilindi.");
        }
        await this.fetchHabits();
      } catch (err) {
        console.error('Odat holatini o‘zgartirishda xatolik:', err);
        toast.error("Odat holatini o'zgartirishda xatolik yuz berdi.");
      }
    },
    openCreateModal() {
      this.editingHabit = null;
      this.confirmDelete = false;
      this.form = {
        title: '',
        description: '',
        recurrence_type: 'daily',
        has_reminder: false,
        reminder_time: '08:00'
      };
      this.showModal = true;
    },
    openEditModal(habit) {
      this.editingHabit = habit;
      this.confirmDelete = false;
      this.form = {
        title: habit.title,
        description: habit.description,
        recurrence_type: habit.recurrence_type,
        has_reminder: false,
        reminder_time: '08:00'
      };
      this.showModal = true;
    },
    closeModal() {
      this.showModal = false;
      this.editingHabit = null;
      this.confirmDelete = false;
    },
    async saveHabit() {
      this.saving = true;
      const toast = useToast();
      try {
        // no headers
        // no headers
        const payload = {
          title: this.form.title,
          description: this.form.description,
          recurrence_type: this.form.recurrence_type
        };

        let habitId = null;
        if (this.editingHabit) {
          await axios.put(`/api/v1/habits/${this.editingHabit.id}/`, payload);
          habitId = this.editingHabit.id;
        } else {
          const res = await axios.post('/api/v1/habits/', payload);
          habitId = res.data.id;
        }

        // If reminder is checked, create/update related Reminder scheduler
        if (this.form.has_reminder && habitId) {
          const timeParts = this.form.reminder_time.split(':');
          const remindAt = new Date();
          remindAt.setHours(parseInt(timeParts[0]), parseInt(timeParts[1]), 0, 0);

          const now = new Date();
          if (remindAt <= now) {
            // If the selected time has already passed today, schedule it starting tomorrow
            remindAt.setDate(remindAt.getDate() + 1);
          }

          const reminderPayload = {
            habit: habitId,
            title: `Eslatma: ${payload.title}`,
            description: payload.description || `Odat bajarish vaqti yetti`,
            remind_at: remindAt.toISOString(),
            recurrence_type: this.form.recurrence_type === 'daily' ? 'daily' : 'weekly',
            status: 'pending'
          };
          await axios.post('/api/v1/reminders/', reminderPayload);
        }

        await this.fetchHabits();
        toast.success("Odat muvaffaqiyatli saqlandi!");
        this.closeModal();
      } catch (err) {
        console.error('Odatni saqlashda xatolik:', err);
        toast.error("Odatni saqlashda xatolik yuz berdi.");
      } finally {
        this.saving = false;
      }
    },
    async deleteHabit() {
      if (!this.confirmDelete) {
        this.confirmDelete = true;
        return;
      }
      this.saving = true;
      const toast = useToast();
      try {
        // no headers
        // no headers
        await axios.delete(`/api/v1/habits/${this.editingHabit.id}/`);
        toast.success("Odat muvaffaqiyatli o'chirildi.");
        await this.fetchHabits();
        this.closeModal();
      } catch (err) {
        console.error('Odatni o‘chirishda xatolik:', err);
        toast.error("Odatni o'chirishda xatolik yuz berdi.");
      } finally {
        this.saving = false;
      }
    }
  }
};
</script>

<style scoped>
.habits-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.habits-header {
  align-items: center;
  padding: 1.2rem 2.0rem;
  background: rgba(15, 23, 42, 0.5);
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.08);
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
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
  background: rgba(56, 189, 248, 0.15);
  border: 1px solid rgba(56, 189, 248, 0.35);
  color: #38bdf8;
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 500;
}

.navigation-group {
  display: flex;
  gap: 0.8rem;
}

.nav-link {
  text-decoration: none;
  font-size: 0.95rem;
  color: #cbd5e1;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.06);
  transition: all 0.2s;
}

.nav-link:hover, .nav-link.router-link-active, .nav-link.router-link-exact-active {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
  border-color: #38bdf8;
  box-shadow: 0 0 10px rgba(56, 189, 248, 0.1);
}

.nav-brand {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.back-btn {
  text-decoration: none;
  font-size: 0.85rem;
  color: #38bdf8;
  font-weight: 500;
}

.back-btn:hover {
  color: #818cf8;
}

.title {
  font-size: 1.5rem;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.habits-body {
  position: relative;
  flex: 1;
  padding: 2.0rem;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.2);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.2rem;
  margin-bottom: 2.0rem;
}

.stat-card {
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
  padding: 1.0rem;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.stat-label {
  font-size: 0.8rem;
  color: #94a3b8;
  font-weight: 600;
}

.stat-value {
  font-size: 1.4rem;
  font-weight: 700;
}

.loading-overlay {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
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

.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  background: rgba(30, 41, 59, 0.3);
  border-radius: 16px;
  border: 1px dashed rgba(255, 255, 255, 0.1);
  max-width: 500px;
  margin: 3rem auto;
}

.empty-icon {
  font-size: 3.5rem;
  margin-bottom: 1rem;
}

.empty-state h3 {
  font-size: 1.2rem;
  margin-bottom: 0.5rem;
}

.empty-state p {
  color: #94a3b8;
  font-size: 0.9rem;
  line-height: 1.5;
  margin-bottom: 1.5rem;
}

.margin-top {
  margin-top: 1rem;
}

.lists-wrapper {
  display: flex;
  flex-direction: column;
  gap: 2.5rem;
}

.list-section {
  display: flex;
  flex-direction: column;
  gap: 1.0rem;
}

.section-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #94a3b8;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 0.5rem;
}

.habits-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.2rem;
}

.habit-card {
  background: rgba(30, 41, 59, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 12px;
  padding: 1.2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  transition: transform 0.2s, background-color 0.2s;
}

.habit-card:hover {
  background: rgba(30, 41, 59, 0.6);
  transform: translateY(-2px);
}

.habit-card.completed {
  background: rgba(16, 185, 129, 0.04);
  border-color: rgba(16, 185, 129, 0.15);
}

.habit-info {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  flex: 1;
}

.habit-meta {
  display: flex;
  gap: 0.6rem;
  align-items: center;
}

.recurrence-badge {
  font-size: 0.7rem;
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  font-weight: 600;
}

.recurrence-badge.daily {
  background: rgba(56, 189, 248, 0.15);
  color: #38bdf8;
}

.recurrence-badge.weekly {
  background: rgba(45, 212, 191, 0.15);
  color: #2dd4bf;
}

.streak-badge {
  font-size: 0.725rem;
  color: #f59e0b;
  font-weight: 700;
}

.habit-title {
  font-size: 1.1rem;
  font-weight: 600;
}

.completed .habit-title {
  text-decoration: line-through;
  color: #94a3b8;
}

.habit-desc {
  font-size: 0.85rem;
  color: #94a3b8;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.habit-actions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.8rem;
}

.circle-check-btn {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.03);
  border: 2px solid rgba(255, 255, 255, 0.12);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}

.circle-check-btn:hover {
  background: rgba(56, 189, 248, 0.1);
  border-color: #38bdf8;
}

.circle-check-btn.active {
  background: #10b981;
  border-color: #10b981;
  color: #0f172a;
  box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);
}

.circle-check-btn .check-icon {
  font-weight: 800;
  font-size: 1.2rem;
}

.actions-group {
  display: flex;
  gap: 0.6rem;
}

.action-link {
  background: transparent;
  border: none;
  font-size: 0.75rem;
  cursor: pointer;
  font-weight: 500;
}

.action-link.edit {
  color: #38bdf8;
}

.action-link.edit:hover {
  color: #818cf8;
}

.mini-empty {
  padding: 1.5rem;
  background: rgba(255, 255, 255, 0.01);
  border-radius: 8px;
  border: 1px dashed rgba(255, 255, 255, 0.05);
  font-size: 0.85rem;
  color: #cbd5e1;
  text-align: center;
}

/* Modal Dialog */
.modal-backdrop {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(15, 23, 42, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  backdrop-filter: blur(5px);
}

.modal-dialog {
  background: #1e293b;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  width: 90%;
  max-width: 500px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  max-height: 90vh;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 1.5rem;
  background: rgba(15, 23, 42, 0.3);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.close-btn {
  background: transparent;
  border: none;
  font-size: 1.8rem;
  color: #94a3b8;
  cursor: pointer;
}

.close-btn:hover {
  color: #f1f5f9;
}

.modal-form {
  overflow-y: auto;
  flex: 1;
  padding: 1.5rem;
}

.form-group {
  margin-bottom: 1.1rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group label {
  font-size: 0.85rem;
  font-weight: 600;
  color: #94a3b8;
}

.input-field {
  background: rgba(15, 23, 42, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #f8fafc;
  padding: 0.7rem 1.0rem;
  border-radius: 8px;
  font-size: 0.95rem;
  outline: none;
  transition: border-color 0.2s;
}

.input-field:focus {
  border-color: #38bdf8;
}

.input-field.textarea {
  min-height: 80px;
  resize: vertical;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.0rem;
}

.self-end {
  align-self: flex-end;
}

.checkbox-group {
  flex-direction: row;
  align-items: center;
  height: 42px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  cursor: pointer;
  font-size: 0.9rem;
  font-weight: 500;
  color: #cbd5e1;
}

.checkbox-label input {
  width: 17px;
  height: 17px;
  accent-color: #38bdf8;
  cursor: pointer;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.8rem;
  margin-top: 1.5rem;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
  padding-top: 1.2rem;
}

.btn {
  padding: 0.6rem 1.2rem;
  border-radius: 8px;
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
}

.btn-primary {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: #0f172a;
}

.btn-secondary {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #cbd5e1;
}

.btn-danger {
  background: #ef4444;
  color: #f8fafc;
  margin-right: auto;
  transition: all 0.2s ease;
}

.btn-danger.confirm-mode {
  background: #dc2626;
  animation: pulse-danger 1.5s infinite;
}

@keyframes pulse-danger {
  0% {
    box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.5);
  }
  70% {
    box-shadow: 0 0 0 8px rgba(220, 38, 38, 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(220, 38, 38, 0);
  }
}

.btn-header-action {
  margin-left: auto;
  margin-right: 1.5rem;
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

/* Responsive Design (Mobile / Tablet) */
@media (max-width: 1024px) {
  .habits-container {
    margin: 1rem;
    max-width: 100%;
  }
}

@media (max-width: 900px) {
  .habits-header {
    padding: 1.2rem 1.5rem;
  }
  .navigation-group {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .btn-header-action {
    margin-left: auto;
    margin-right: 1rem;
  }
  .habits-container {
    margin: 0;
    min-height: 100dvh;
    border-radius: 0;
    border: none;
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 1rem !important;
  }
  .habits-body {
    padding: 1rem;
  }
  .habits-grid {
    grid-template-columns: repeat(2, 1fr) !important;
  }
}

@media (max-width: 600px) {
  .habits-grid {
    grid-template-columns: 1fr !important;
  }
  .stats-grid {
    grid-template-columns: 1fr !important;
  }
  .form-row {
    grid-template-columns: 1fr !important;
  }
  .modal-dialog {
    width: 95% !important;
    margin: 1rem auto;
  }
}
</style>
