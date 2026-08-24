<template>
  <AppLayout badge="Taqvim">
    <!-- Calendar Subbar Navigation Controls -->
    <div class="calendar-subbar">
      <div class="nav-controls">
        <button
          class="icon-btn"
          @click="navigate(-1)"
        >
          &larr;
        </button>
        <button
          class="nav-btn"
          @click="setToday"
        >
          Bugun
        </button>
        <button
          class="icon-btn"
          @click="navigate(1)"
        >
          &rarr;
        </button>
        <span class="current-date-title">{{ viewTitle }}</span>
      </div>

      <div class="view-toggles">
        <button
          :class="['toggle-btn', { active: currentView === 'month' }]"
          @click="setView('month')"
        >
          Oy
        </button>
        <button
          :class="['toggle-btn', { active: currentView === 'week' }]"
          @click="setView('week')"
        >
          Hafta
        </button>
        <button
          :class="['toggle-btn', { active: currentView === 'day' }]"
          @click="setView('day')"
        >
          Kun
        </button>
      </div>
    </div>

    <!-- Calendar View Areas -->
    <main class="calendar-body">
      <!-- Loading state -->
      <div
        v-if="loading"
        style="padding: 0 0 1rem 0;"
      >
        <div
          class="weekdays-header"
          style="opacity: 0.5; margin-bottom: 0.5rem;"
        >
          <div
            v-for="d in weekdayNames"
            :key="d"
            class="weekday-name"
          >
            {{ d }}
          </div>
        </div>
        <div
          class="month-grid"
          style="min-height: 480px; gap: 6px; display: grid; grid-template-columns: repeat(7, 1fr);"
        >
          <SkeletonCard
            v-for="i in 35"
            :key="i"
            height="90px"
            style="border-radius: 8px;"
          />
        </div>
      </div>

      <!-- Month Grid View -->
      <div
        v-if="currentView === 'month'"
        class="month-view"
      >
        <div class="weekdays-header">
          <div
            v-for="day in weekdayNames"
            :key="day"
            class="weekday-name"
          >
            {{ day }}
          </div>
        </div>
        <div class="month-grid">
          <div
            v-for="(day, index) in monthDays"
            :key="index"
            :class="['grid-cell', { 'other-month': !day.isCurrentMonth, 'today': day.isToday }]"
            @click="openQuickCreate(day.date)"
          >
            <div class="cell-header">
              <span class="day-number">{{ day.date.getDate() }}</span>
            </div>
            <div class="cell-items-container">
              <div
                v-for="item in day.items"
                :key="item.id"
                :class="['calendar-badge', item.type]"
                :style="{ borderLeftColor: item.color }"
                @click.stop="viewItemDetails(item)"
              >
                <span class="badge-time">{{ formatTime(item.start) }}</span>
                <span class="badge-title">{{ item.title }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Week View -->
      <div
        v-if="currentView === 'week'"
        class="week-view"
      >
        <div class="week-timeline-header">
          <div class="time-column-header" />
          <div
            v-for="day in weekDays"
            :key="day.date"
            :class="['weekday-column-header', { 'today': day.isToday }]"
            @click="openQuickCreate(day.date)"
          >
            <span class="day-label">{{ weekdayNames[day.date.getDay()] }}</span>
            <span class="number-label">{{ day.date.getDate() }}</span>
          </div>
        </div>
        <div class="week-timeline-body">
          <div class="time-column">
            <div
              v-for="hour in 24"
              :key="hour"
              class="hour-marker"
            >
              {{ formatHour(hour - 1) }}
            </div>
          </div>
          <div
            v-for="day in weekDays"
            :key="day.date"
            class="week-day-column"
            @click="openQuickCreate(day.date)"
          >
            <div
              v-for="hour in 24"
              :key="hour"
              class="hour-cell"
            />
            <!-- Render Week Items Absolute Positions -->
            <div
              v-for="item in day.items"
              :key="item.id"
              class="absolute-calendar-card"
              :style="getItemWeeklyStyle(item)"
              @click.stop="viewItemDetails(item)"
            >
              <div
                class="card-inner"
                :style="{ borderLeftColor: item.color }"
              >
                <div class="item-time">
                  {{ formatTimeRange(item) }}
                </div>
                <div class="item-title">
                  {{ item.title }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Day View -->
      <div
        v-if="currentView === 'day'"
        class="day-view"
        @click="openQuickCreate(currentDate)"
      >
        <div class="day-timeline-body">
          <div class="time-column">
            <div
              v-for="hour in 24"
              :key="hour"
              class="hour-marker"
            >
              {{ formatHour(hour - 1) }}
            </div>
          </div>
          <div class="day-column">
            <div
              v-for="hour in 24"
              :key="hour"
              class="hour-cell"
            />
            <!-- Render Day Items Absolute Positions -->
            <div
              v-for="item in dayItems"
              :key="item.id"
              class="absolute-calendar-card day-mode"
              :style="getItemWeeklyStyle(item)"
              @click.stop="viewItemDetails(item)"
            >
              <div
                class="card-inner"
                :style="{ borderLeftColor: item.color }"
              >
                <div class="item-time">
                  {{ formatTimeRange(item) }}
                </div>
                <h4 class="item-title">
                  {{ item.title }}
                </h4>
                <p
                  v-if="item.description"
                  class="item-desc"
                >
                  {{ item.description }}
                </p>
                <div
                  v-if="item.location"
                  class="item-loc"
                >
                  📍 {{ item.location }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- Create/Edit Modal Dialog -->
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
          <h3>{{ editingItem ? (editingItem.type === 'task' ? 'Vazifani ko\'rish' : 'Tahrirlash') : 'Yangi hodisa yaratish' }}</h3>
          <button
            class="close-btn"
            @click="closeModal"
          >
            &times;
          </button>
        </div>
        <form
          class="modal-form"
          @submit.prevent="saveEvent"
        >
          <div class="form-group">
            <label>Sarlavha</label>
            <input
              v-model="form.title"
              type="text"
              required
              :disabled="editingItem && editingItem.type === 'task'"
              placeholder="Masalan: Uchrashuv yoki Eslatma"
              class="input-field"
            >
          </div>
          <div class="form-group">
            <label>Tavsif</label>
            <textarea
              v-model="form.description"
              :disabled="editingItem && editingItem.type === 'task'"
              placeholder="Uchrashuv maqsadi va tarkibi..."
              class="input-field textarea"
            />
          </div>

          <div class="form-row">
            <div class="form-group">
              <label>{{ editingItem && editingItem.type === 'task' ? 'Muddati (Due Date)' : 'Boshlanish vaqti' }}</label>
              <input
                v-model="form.start_time"
                type="datetime-local"
                required
                :disabled="editingItem && editingItem.type === 'task'"
                class="input-field"
              >
            </div>
            <div
              v-if="!editingItem || editingItem.type !== 'task'"
              class="form-group"
            >
              <label>Tugash vaqti</label>
              <input
                v-model="form.end_time"
                type="datetime-local"
                class="input-field"
              >
            </div>
          </div>

          <div
            v-if="!editingItem || editingItem.type !== 'task'"
            class="form-row"
          >
            <div class="form-group">
              <label>Manzil (Ixtiyoriy)</label>
              <input
                v-model="form.location"
                type="text"
                placeholder="Uyda, ofisda yoki Havola"
                class="input-field"
              >
            </div>
            <div class="form-group">
              <label>Rangli belgi</label>
              <div class="color-picker">
                <span
                  v-for="c in colorOptions"
                  :key="c"
                  :class="['color-dot', { selected: form.color === c }]"
                  :style="{ backgroundColor: c }"
                  @click="form.color = c"
                />
              </div>
            </div>
          </div>

          <!-- Event Reminder Checkbox -->
          <div
            v-if="!editingItem || editingItem.type !== 'task'"
            class="form-group checkbox-group"
          >
            <label class="checkbox-label">
              <input
                v-model="form.has_reminder"
                type="checkbox"
              >
              <span>Avtomatlashtirilgan bildirishnoma eslatmasini qo'shish</span>
            </label>
          </div>

          <div class="modal-actions">
            <button
              v-if="editingItem"
              type="button"
              class="btn btn-danger"
              :class="{ 'confirm-mode': confirmDelete }"
              @click="deleteEvent"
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
              v-if="!editingItem || editingItem.type !== 'task'"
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
import axios from 'axios'
import AppLayout from '../components/AppLayout.vue'
import SkeletonCard from '../components/SkeletonCard.vue'
import { useToast } from '../composables/useToast'

export default {
  name: 'CalendarView',
  components: { AppLayout, SkeletonCard },
  data() {
    return {
      currentView: 'month',
      currentDate: new Date(),
      weekdayNames: ['Yak', 'Dush', 'Sesh', 'Chor', 'Pay', 'Jum', 'Shan'],
      colorOptions: ['#4f46e5', '#10b981', '#f59e0b', '#ef4444', '#06b6d4', '#ec4899'],
      events: [],
      tasks: [],
      loading: false,
      saving: false,
      showModal: false,
      editingItem: null,
      confirmDelete: false,
      form: {
        title: '',
        description: '',
        start_time: '',
        end_time: '',
        location: '',
        color: '#4f46e5',
        has_reminder: true
      }
    };
  },
  computed: {
    viewTitle() {
      const year = this.currentDate.getFullYear();
      const monthNames = [
        'Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun',
        'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr'
      ];
      if (this.currentView === 'month') {
        return `${monthNames[this.currentDate.getMonth()]} ${year}`;
      } else if (this.currentView === 'week') {
        const start = this.getStartOfWeek(this.currentDate);
        const end = new Date(start);
        end.setDate(start.getDate() + 6);
        return `${start.getDate()} - ${end.getDate()} ${monthNames[end.getMonth()]} ${end.getFullYear()}`;
      } else {
        return `${this.currentDate.getDate()} ${monthNames[this.currentDate.getMonth()]} ${year}`;
      }
    },
    // Map tasks and events to unified list
    calendarItems() {
      const list = [];
      // Model Events
      this.events.forEach(e => {
        list.push({
          id: e.id,
          type: 'event',
          title: e.title,
          description: e.description,
          start: new Date(e.start_time),
          end: e.end_time ? new Date(e.end_time) : new Date(new Date(e.start_time).getTime() + 3600000),
          location: e.location,
          color: e.color || '#4f46e5',
          original: e
        });
      });
      // Model Tasks with due dates
      this.tasks.forEach(t => {
        if (t.due_at) {
          list.push({
            id: t.id,
            type: 'task',
            title: `📋 ${t.title}`,
            description: t.description,
            start: new Date(t.due_at),
            end: new Date(new Date(t.due_at).getTime() + 1800000), // Default 30 min duration
            color: t.priority === 'urgent' ? '#ef4444' : t.priority === 'high' ? '#f59e0b' : '#38bdf8',
            original: t
          });
        }
      });
      return list;
    },
    // Month Grid Data Builder
    monthDays() {
      const year = this.currentDate.getFullYear();
      const month = this.currentDate.getMonth();
      const firstDay = new Date(year, month, 1);
      const startDayOffset = firstDay.getDay(); // 0 is Sun, 1 is Mon...

      const days = [];

      // Padding days from previous month
      const prevMonthEnd = new Date(year, month, 0).getDate();
      for (let i = startDayOffset - 1; i >= 0; i--) {
        const d = new Date(year, month - 1, prevMonthEnd - i);
        days.push({
          date: d,
          isCurrentMonth: false,
          isToday: this.isSameDay(d, new Date()),
          items: this.getItemsForDate(d)
        });
      }

      // Current month days
      const daysInCurrentMonth = new Date(year, month + 1, 0).getDate();
      for (let i = 1; i <= daysInCurrentMonth; i++) {
        const d = new Date(year, month, i);
        days.push({
          date: d,
          isCurrentMonth: true,
          isToday: this.isSameDay(d, new Date()),
          items: this.getItemsForDate(d)
        });
      }

      // Padding days for next month
      const totalCells = days.length > 35 ? 42 : 35;
      const nextMonthPadding = totalCells - days.length;
      for (let i = 1; i <= nextMonthPadding; i++) {
        const d = new Date(year, month + 1, i);
        days.push({
          date: d,
          isCurrentMonth: false,
          isToday: this.isSameDay(d, new Date()),
          items: this.getItemsForDate(d)
        });
      }

      return days;
    },
    // Week view columns
    weekDays() {
      const start = this.getStartOfWeek(this.currentDate);
      const days = [];
      for (let i = 0; i < 7; i++) {
        const d = new Date(start);
        d.setDate(start.getDate() + i);
        days.push({
          date: d,
          isToday: this.isSameDay(d, new Date()),
          items: this.getItemsForDate(d)
        });
      }
      return days;
    },
    // Day view items list
    dayItems() {
      return this.getItemsForDate(this.currentDate);
    }
  },
  mounted() {
    this.fetchCalendarData();
  },
  methods: {
    async fetchCalendarData() {
      this.loading = true
      try {
        // Fetch events
        const eventsRes = await axios.get('/api/v1/calendar-events/')
        this.events = eventsRes.data

        // Fetch tasks
        const tasksRes = await axios.get('/api/v1/tasks/')
        this.tasks = tasksRes.data
      } catch (err) {
        console.error('Taqvim ma’lumotlarini yuklashda xatolik:', err)
      } finally {
        this.loading = false
      }
    },
    navigate(delta) {
      if (this.currentView === 'month') {
        const d = new Date(this.currentDate);
        d.setMonth(d.getMonth() + delta);
        this.currentDate = d;
      } else if (this.currentView === 'week') {
        const d = new Date(this.currentDate);
        d.setDate(d.getDate() + delta * 7);
        this.currentDate = d;
      } else {
        const d = new Date(this.currentDate);
        d.setDate(d.getDate() + delta);
        this.currentDate = d;
      }
    },
    setView(viewType) {
      this.currentView = viewType;
    },
    setToday() {
      this.currentDate = new Date();
    },
    isSameDay(d1, d2) {
      return (
        d1.getFullYear() === d2.getFullYear() &&
        d1.getMonth() === d2.getMonth() &&
        d1.getDate() === d2.getDate()
      );
    },
    getStartOfWeek(date) {
      const d = new Date(date);
      const day = d.getDay();
      const diff = d.getDate() - day; // Adjust to Sunday
      return new Date(d.setDate(diff));
    },
    getItemsForDate(date) {
      return this.calendarItems.filter(item => this.isSameDay(item.start, date))
        .sort((a, b) => a.start.getTime() - b.start.getTime());
    },
    formatTime(date) {
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    },
    formatHour(hour) {
      return `${String(hour).padStart(2, '0')}:00`;
    },
    formatTimeRange(item) {
      const start = item.start.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
      const end = item.end.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
      return `${start} - ${end}`;
    },
    getItemWeeklyStyle(item) {
      const startHour = item.start.getHours() + item.start.getMinutes() / 60;
      const endHour = item.end.getHours() + item.end.getMinutes() / 60;
      const duration = Math.max(0.5, endHour - startHour);

      const topPosition = startHour * 60 + 2; // 60px height per hour
      const heightPosition = duration * 60 - 4; // padding offset

      return {
        top: `${topPosition}px`,
        height: `${heightPosition}px`,
        backgroundColor: `${item.color}22`,
        borderLeftColor: item.color
      };
    },
    openQuickCreate(date) {
      if (this.loading) return;
      this.editingItem = null;
      this.confirmDelete = false;

      const now = new Date();
      const startDateTime = new Date(date);
      startDateTime.setHours(now.getHours(), 0, 0, 0);

      const endDateTime = new Date(startDateTime);
      endDateTime.setHours(startDateTime.getHours() + 1);

      const toFormat = (d) => {
        const y = d.getFullYear();
        const m = String(d.getMonth() + 1).padStart(2, '0');
        const dy = String(d.getDate()).padStart(2, '0');
        const h = String(d.getHours()).padStart(2, '0');
        const min = String(d.getMinutes()).padStart(2, '0');
        return `${y}-${m}-${dy}T${h}:${min}`;
      };

      const startStr = toFormat(startDateTime);
      const endStr = toFormat(endDateTime);

      this.form = {
        title: '',
        description: '',
        start_time: startStr,
        end_time: endStr,
        location: '',
        color: '#4f46e5',
        has_reminder: true
      };
      this.showModal = true;
    },
    viewItemDetails(item) {
      this.editingItem = item;
      this.confirmDelete = false;

      const toLocalISOString = (d) => {
        const offset = d.getTimezoneOffset();
        const local = new Date(d.getTime() - (offset * 60 * 1000));
        return local.toISOString().slice(0, 16);
      };

      const cleanTitle = item.type === 'task' ? item.title.replace(/^📋\s*/, '') : item.title;

      this.form = {
        title: cleanTitle,
        description: item.description || '',
        start_time: toLocalISOString(item.start),
        end_time: item.end ? toLocalISOString(item.end) : '',
        location: item.location || '',
        color: item.color,
        has_reminder: item.type !== 'task'
      };
      this.showModal = true;
    },
    closeModal() {
      this.showModal = false;
      this.editingItem = null;
      this.confirmDelete = false;
    },
    async saveEvent() {
      this.saving = true
      try {
        const payload = { ...this.form }

        if (this.editingItem) {
          // Update
          await axios.put(`/api/v1/calendar-events/${this.editingItem.id}/`, payload)
        } else {
          // Store
          const response = await axios.post('/api/v1/calendar-events/', payload)

          // Optionally register a Reminder trigger (TASK-066)
          if (this.form.has_reminder) {
            const eventId = response.data.id
            let remindTime = new Date(payload.start_time).getTime() - 15 * 60 * 1000
            const now = Date.now()
            if (remindTime < now + 5000) {
              // If the scheduled reminder time falls in the past, trigger it immediately (10 seconds from now)
              remindTime = now + 10 * 1000
            }
            const remindPayload = {
              calendar_event: eventId,
              title: `Eslatma: ${payload.title}`,
              description: payload.description,
              remind_at: new Date(remindTime).toISOString(),
              recurrence_type: 'one_time',
              status: 'pending'
            }
            await axios.post('/api/v1/reminders/', remindPayload)
          }
        }
        await this.fetchCalendarData()
        this.closeModal()
      } catch (err) {
        console.error('Hodisani saqlashda xatolik:', err)
        useToast().error(err.response?.data?.start_time || 'Kutilmagan xatolik, iltimos tekshiring.')
      } finally {
        this.saving = false
      }
    },
    async deleteEvent() {
      if (!this.confirmDelete) {
        this.confirmDelete = true
        return;
      }
      this.saving = true
      const toast = useToast();
      try {
        if (this.editingItem && this.editingItem.type === 'task') {
          await axios.delete(`/api/v1/tasks/${this.editingItem.id}/delete/`)
          toast.success("Vazifa muvaffaqiyatli o'chirildi.")
        } else {
          await axios.delete(`/api/v1/calendar-events/${this.editingItem.id}/`)
          toast.success("Hodisa muvaffaqiyatli o'chirildi.")
        }
        await this.fetchCalendarData()
        this.closeModal()
      } catch (err) {
        console.error('Hodisani o‘chirishda xatolik:', err)
        toast.error("O'chirishda xatolik yuz berdi.")
      } finally {
        this.saving = false
      }
    }
  }
};
</script>

<style scoped>
.calendar-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.calendar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 2.0rem;
  background: rgba(15, 23, 42, 0.5);
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.08);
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
  transition: color 0.2s;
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

.nav-controls {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.nav-btn, .icon-btn, .toggle-btn {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #cbd5e1;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s ease;
}

.icon-btn {
  padding: 0.5rem 0.8rem;
}

.nav-btn:hover, .icon-btn:hover, .toggle-btn:hover {
  background: rgba(255, 255, 255, 0.12);
  color: #f8fafc;
  border-color: rgba(255, 255, 255, 0.2);
}

.current-date-title {
  font-size: 1.15rem;
  font-weight: 600;
  min-width: 180px;
  text-align: center;
}

.view-toggles {
  display: flex;
  background: rgba(255, 255, 255, 0.03);
  padding: 0.2rem;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.toggle-btn {
  border: none;
  background: transparent;
  padding: 0.4rem 1.1rem;
  border-radius: 8px;
}

.toggle-btn.active {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: #0f172a;
  font-weight: 600;
  box-shadow: 0 4px 10px rgba(56, 189, 248, 0.25);
}

.calendar-body {
  position: relative;
  flex: 1;
  overflow-y: auto;
  background: rgba(15, 23, 42, 0.2);
}

.loading-overlay {
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(15, 23, 42, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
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

/* Month View layout */
.month-view {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.weekdays-header {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  background: rgba(255, 255, 255, 0.02);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  font-weight: 600;
}

.weekday-name {
  padding: 0.8rem;
  text-align: center;
  color: #94a3b8;
  font-size: 0.85rem;
  border-right: 1px solid rgba(255, 255, 255, 0.04);
}

.month-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  flex: 1;
}

.grid-cell {
  min-height: 110px;
  border-right: 1px solid rgba(255, 255, 255, 0.04);
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  padding: 0.5rem;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  transition: background 0.15s;
}

.grid-cell:hover {
  background: rgba(255, 255, 255, 0.02);
}

.grid-cell.other-month {
  opacity: 0.3;
}

.grid-cell.today {
  background: rgba(56, 189, 248, 0.05);
}

.grid-cell.today .day-number {
  color: #38bdf8;
  background: rgba(56, 189, 248, 0.15);
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}

.cell-header {
  margin-bottom: 0.4rem;
  font-size: 0.85rem;
  font-weight: 600;
}

.cell-items-container {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  flex: 1;
  overflow: hidden;
}

.calendar-badge {
  font-size: 0.75rem;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  border-left: 3px solid #64748b;
  white-space: nowrap;
  text-overflow: ellipsis;
  overflow: hidden;
  font-weight: 500;
}

.calendar-badge.event {
  background: rgba(79, 70, 229, 0.2);
  color: #c7d2fe;
}

.calendar-badge.task {
  background: rgba(56, 189, 248, 0.15);
  color: #bae6fd;
}

/* Week & Day Timeline layouts */
.week-view {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.week-timeline-header {
  display: grid;
  grid-template-columns: 60px repeat(7, 1fr);
  background: rgba(255, 255, 255, 0.02);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.time-column-header {
  border-right: 1px solid rgba(255, 255, 255, 0.04);
}

.weekday-column-header {
  padding: 0.7rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  border-right: 1px solid rgba(255, 255, 255, 0.04);
  cursor: pointer;
  transition: background 0.15s;
}

.weekday-column-header:hover {
  background: rgba(255, 255, 255, 0.02);
}

.weekday-column-header.today {
  color: #38bdf8;
  background: rgba(56, 189, 248, 0.05);
}

.weekday-column-header .day-label {
  font-size: 0.75rem;
  color: #94a3b8;
  text-transform: uppercase;
}

.weekday-column-header.today .day-label {
  color: #38bdf8;
}

.weekday-column-header .number-label {
  font-size: 1.2rem;
  font-weight: 700;
}

.week-timeline-body, .day-timeline-body {
  display: grid;
  grid-template-columns: 60px repeat(7, 1fr);
  position: relative;
  height: 1440px; /* 60px * 24 */
}

.day-timeline-body {
  grid-template-columns: 60px 1fr;
}

.time-column {
  border-right: 1px solid rgba(255, 255, 255, 0.04);
  background: rgba(15, 23, 42, 0.1);
}

.hour-marker {
  height: 60px;
  font-size: 0.75rem;
  color: #94a3b8;
  text-align: right;
  padding-right: 0.5rem;
  margin-top: -6px;
}

.week-day-column, .day-column {
  position: relative;
  border-right: 1px solid rgba(255, 255, 255, 0.04);
  cursor: pointer;
}

.hour-cell {
  height: 60px;
  border-bottom: 1px dashed rgba(255, 255, 255, 0.02);
}

/* Common absolute positioning card styles */
.absolute-calendar-card {
  position: absolute;
  left: 6px;
  right: 6px;
  border-radius: 6px;
  padding: 0.4rem;
  font-size: 0.75rem;
  cursor: pointer;
  overflow: hidden;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
  transition: transform 0.15s, box-shadow 0.15s;
}

.absolute-calendar-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
  z-index: 5;
}

.card-inner {
  height: 100%;
  border-left: 3.5px solid #64748b;
  padding-left: 0.4rem;
  display: flex;
  flex-direction: column;
}

.item-time {
  font-size: 0.7rem;
  font-weight: 600;
  color: transparent;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
}

.item-title {
  font-weight: 600;
  margin-top: 0.1rem;
  white-space: nowrap;
  text-overflow: ellipsis;
  overflow: hidden;
}

/* Day Mode Event Adjustments */
.absolute-calendar-card.day-mode {
  left: 20px;
  right: 20px;
  border-radius: 12px;
  padding: 0.8rem;
}

.absolute-calendar-card.day-mode .item-time {
  font-size: 0.825rem;
}

.absolute-calendar-card.day-mode .item-title {
  font-size: 1.05rem;
  font-weight: 700;
}

.absolute-calendar-card.day-mode .item-desc {
  font-size: 0.85rem;
  color: #94a3b8;
  margin-top: 0.3rem;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.absolute-calendar-card.day-mode .item-loc {
  font-size: 0.8rem;
  color: #38bdf8;
  margin-top: 0.4rem;
}

/* Modal Dialog Styles */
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
  max-width: 580px;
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
  transition: color 0.15s;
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
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-field:focus {
  border-color: #38bdf8;
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.15);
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

.color-picker {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  height: 40px;
}

.color-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  cursor: pointer;
  border: 2px solid transparent;
  transition: transform 0.15s, border-color 0.15s;
}

.color-dot:hover {
  transform: scale(1.1);
}

.color-dot.selected {
  border-color: #f8fafc;
  transform: scale(1.15);
}

.checkbox-group {
  flex-direction: row;
  align-items: center;
  margin-top: 0.2rem;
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
  transition: opacity 0.15s;
}

.btn:hover {
  opacity: 0.9;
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
}

/* base header panel layout values */
.calendar-header-main {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 2.0rem;
  background: rgba(15, 23, 42, 0.5);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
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
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.06);
  transition: all 0.2s;
}
.nav-link:hover, .nav-link.router-link-active, .nav-link.router-link-exact-active {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
  border-color: #38bdf8;
  box-shadow: 0 0 10px rgba(56, 189, 248, 0.1);
}

/* Calendar Subbar styling */
.calendar-subbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.0rem 2.0rem;
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.08);
  background: rgba(15, 23, 42, 0.25);
  gap: 1.5rem;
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

/* Responsive Styles */
@media (max-width: 1024px) {
  .calendar-container {
    margin: 1rem;
    max-width: 100%;
  }
}

@media (max-width: 900px) {
  .calendar-header-main {
    padding: 1.2rem 1.5rem;
  }
  .navigation-group {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .calendar-subbar {
    padding: 1.0rem 1.5rem;
    flex-wrap: wrap;
    gap: 1rem;
  }
  .calendar-container {
    margin: 0;
    min-height: 100dvh;
    border-radius: 0;
    border: none;
  }
}

@media (max-width: 768px) {
  .calendar-subbar {
    flex-direction: column;
    align-items: stretch;
  }
  .nav-controls {
    justify-content: space-between;
  }
  .view-toggles {
    justify-content: center;
  }
  .calendar-body {
    padding: 0.5rem;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    width: 100%;
    max-width: 100%;
    overflow-y: visible;
    box-sizing: border-box;
  }
  .month-view {
    min-width: 580px;
  }
  .week-view {
    min-width: 700px;
  }
  .day-view {
    min-width: 480px;
  }
  .form-row {
    grid-template-columns: 1fr !important;
    gap: 0.5rem;
  }
  .modal-dialog {
    width: 95% !important;
    margin: 1rem auto;
  }
}
</style>
