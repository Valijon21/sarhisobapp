<template>
  <div class="search-view">
    <!-- Main Content -->
    <main class="search-main-container">
      <div class="search-panel">
        <!-- Search bar panel -->
        <div class="search-input-wrapper">
          <input
            v-model="query"
            type="text"
            placeholder="Qidiruv so'zini kiriting..."
            class="input-search"
            @input="debounceSearch"
            @keyup.enter="performSearch"
          >
          <button
            class="btn-search-trigger"
            @click="performSearch"
          >
            🔍 Qidiruv
          </button>
        </div>

        <!-- Filter bar toolbar -->
        <div class="filters-toolbar">
          <div class="filter-group">
            <label>Turi:</label>
            <select
              v-model="itemType"
              class="form-select"
              style="max-width: 220px;"
              @change="performSearch"
            >
              <option value="all">
                Barchasi
              </option>
              <option value="tasks">
                Vazifalar
              </option>
              <option value="reminders">
                Eslatmalar (Reminders)
              </option>
              <option value="notes">
                Eslatmalar (Notes)
              </option>
              <option value="voice">
                Ovozlar
              </option>
            </select>
          </div>

          <!-- Advanced collapse options trigger -->
          <button
            class="btn-toggle-adv"
            @click="toggleAdvanced"
          >
            {{ showAdvanced ? "Filtrlarni yopish 🔼" : "Kengaytirilgan filtrlar 🔽" }}
          </button>
        </div>

        <!-- Advanced Filter contents -->
        <transition name="slide-fade">
          <div
            v-if="showAdvanced"
            class="advanced-filter-panel"
          >
            <!-- Priority (Only tasks) -->
            <div
              v-if="itemType === 'all' || itemType === 'tasks'"
              class="adv-col"
            >
              <label>Muhimlik darajasi:</label>
              <select
                v-model="priority"
                class="select-filter-sub"
                @change="performSearch"
              >
                <option value="">
                  Barchasi
                </option>
                <option value="low">
                  Past
                </option>
                <option value="medium">
                  O'rta
                </option>
                <option value="high">
                  Yuqori
                </option>
                <option value="urgent">
                  Shoshilinch
                </option>
              </select>
            </div>

            <!-- Status (Only tasks) -->
            <div
              v-if="itemType === 'all' || itemType === 'tasks'"
              class="adv-col"
            >
              <label>Holati:</label>
              <select
                v-model="status"
                class="select-filter-sub"
                @change="performSearch"
              >
                <option value="">
                  Barchasi
                </option>
                <option value="pending">
                  Kutilmoqda
                </option>
                <option value="in_progress">
                  Jarayonda
                </option>
                <option value="completed">
                  Bajarildi
                </option>
              </select>
            </div>

            <!-- Date limits -->
            <div class="adv-col">
              <label>Boshlanish sanasi:</label>
              <input
                v-model="startDate"
                type="datetime-local"
                class="input-date-sub"
                @change="performSearch"
              >
            </div>

            <div class="adv-col">
              <label>Tugash sanasi:</label>
              <input
                v-model="endDate"
                type="datetime-local"
                class="input-date-sub"
                @change="performSearch"
              >
            </div>
          </div>
        </transition>

        <!-- Search Results Grid Feed -->
        <div class="results-body">
          <div
            v-if="loading"
            style="padding: 1.5rem 0;"
          >
            <SkeletonList
              :rows="5"
              :has-avatar="false"
              :has-subtitle="true"
            />
          </div>

          <div
            v-else-if="results.length === 0"
            class="empty-state-container"
          >
            <AppEmptyState
              type="search"
              title="Qidiruv natijalari topilmadi"
              description="Siz yozgan kalit so'z bo'yicha hech qanday vazifa, odat yoki eslatma topilmadi. Qidiruv so'zini boshqacha kiritib ko'ring."
            />
          </div>

          <div
            v-else
            class="results-list"
          >
            <h4 class="results-title-header">
              {{ query.trim() ? "Qidiruv natijalari" : "Oxirgi yozuvlar" }}
            </h4>
            <div
              v-for="item in results"
              :key="item.id"
              class="result-card-glass"
              :class="item.type"
            >
              <!-- Card Header -->
              <div class="card-header-meta">
                <span
                  class="type-capsule"
                  :class="item.type"
                >{{ getTypeLabel(item.type) }}</span>
                <span class="score-badge">Moslik darajasi: {{ item.score * 10 }}%</span>
              </div>

              <!-- Title / Content -->
              <h3 class="card-title">
                {{ item.title }}
              </h3>
              <p
                v-if="item.description"
                class="card-desc"
              >
                {{ item.description }}
              </p>

              <!-- Card specific metas -->
              <div class="card-footer-meta">
                <div
                  v-if="item.type === 'task'"
                  class="task-details"
                >
                  <span class="meta-element">Prioritet: <strong>{{ item.meta.priority }}</strong></span>
                  <span class="meta-element">Holat: <strong>{{ item.meta.status }}</strong></span>
                  <span
                    v-if="item.meta.due_at"
                    class="meta-element"
                  >Muddati: {{ formatDate(item.meta.due_at) }}</span>
                </div>
                <div
                  v-else-if="item.type === 'reminder'"
                  class="reminder-details"
                >
                  <span
                    v-if="item.meta.remind_at"
                    class="meta-element"
                  >Signal vaqti: {{ formatDate(item.meta.remind_at) }}</span>
                  <span class="meta-element">Holat: <strong>{{ item.meta.status }}</strong></span>
                </div>
                <div
                  v-else-if="item.type === 'note'"
                  class="note-details"
                >
                  <span class="meta-element">Yaratilgan: {{ formatDate(item.meta.updated_at) }}</span>
                </div>
                <div
                  v-else-if="item.type === 'voice'"
                  class="voice-details"
                >
                  <audio
                    :src="item.meta.file_url"
                    controls
                    class="player-mini"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios';
import SkeletonList from '../components/SkeletonList.vue';
import AppEmptyState from '../components/AppEmptyState.vue';

export default {
  name: 'SearchView',
  components: { SkeletonList, AppEmptyState },
  data() {
    return {
      mobileMenuOpen: false,
      query: '',
      itemType: 'all',
      showAdvanced: false,
      priority: '',
      status: '',
      startDate: '',
      endDate: '',
      results: [],
      loading: false,
      debounceTimer: null,
      searchController: null
    };
  },
  created() {
    this.performSearch();
  },
  beforeUnmount() {
    clearTimeout(this.debounceTimer);
    this.searchController?.abort();
  },
  methods: {
    debounceSearch() {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = setTimeout(() => {
        this.performSearch();
      }, 400);
    },
    async performSearch() {
      clearTimeout(this.debounceTimer);
      this.searchController?.abort();
      const controller = new AbortController();
      this.searchController = controller;
      this.loading = true;
      try {
        // no headers
        const params = {
          q: this.query,
          type: this.itemType
        };

        if (this.priority) params.priority = this.priority;
        if (this.status) params.status = this.status;
        if (this.startDate) params.start_date = new Date(this.startDate).toISOString();
        if (this.endDate) params.end_date = new Date(this.endDate).toISOString();

        const res = await axios.get('/api/v1/search/', { params, signal: controller.signal });
        if (!controller.signal.aborted) this.results = res.data;
      } catch (err) {
        if (!controller.signal.aborted) console.error('Unified Search error:', err);
      } finally {
        if (!controller.signal.aborted) this.loading = false;
      }
    },
    toggleAdvanced() {
      this.showAdvanced = !this.showAdvanced;
    },
    getTypeLabel(type) {
      const labels = {
        task: "Vazifa (Task)",
        reminder: "Eslatkich (Reminder)",
        note: "Eslatma (Note)",
        voice: "Ovozli Xabar"
      };
      return labels[type] || type;
    },
    formatDate(ds) {
      if (!ds) return '';
      const d = new Date(ds);
      return d.toLocaleDateString('uz-UZ', {
        month: 'short',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
      });
    }
  }
};
</script>

<style scoped>
.search-page-wrap {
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

/* Header style styling */
.search-header {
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

/* Main Container Workspace */
.search-main-container {
  flex: 1;
  display: flex;
  justify-content: center;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.search-panel {
  width: 100%;
  max-width: 1200px;
  min-height: calc(100vh - 200px);
  padding: 1.5rem 0rem;
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.card-glass {
  background: rgba(255, 255, 255, 0.02);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 20px;
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}

/* Search bar control */
.search-input-wrapper {
  display: flex;
  gap: 1rem;
  width: 100%;
}
.input-search {
  flex: 1;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 1rem 1.5rem;
  color: #f1f3f9;
  font-size: 1.1rem;
  outline: none;
  transition: all 0.3s ease;
}
.input-search:focus {
  border-color: #6366f1;
  box-shadow: 0 0 10px rgba(99, 102, 241, 0.15);
}
.btn-search-trigger {
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  color: #fff;
  border: none;
  font-weight: 600;
  padding: 0 2rem;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
}
.btn-search-trigger:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
}

/* Filters toolbar selectors */
.filters-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 1rem;
}
.filter-group {
  display: flex;
  align-items: center;
  gap: 1rem;
}
.select-filter {
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.1);
  padding: 0.5rem 1rem;
  border-radius: 8px;
  color: #f1f3f9;
  outline: none;
  cursor: pointer;
}
.btn-toggle-adv {
  background: transparent;
  border: none;
  color: #2dd4bf;
  cursor: pointer;
  font-weight: 500;
  transition: color 0.2s;
}
.btn-toggle-adv:hover {
  color: #f472b6;
}

/* Advanced collapse options */
.advanced-filter-panel {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
  background: rgba(255, 255, 255, 0.01);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 12px;
  padding: 1.5rem;
}
.adv-col {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.adv-col label {
  font-size: 0.85rem;
  color: #94a3b8;
}
.select-filter-sub, .input-date-sub {
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 8px;
  padding: 0.5rem;
  color: white;
  outline: none;
  font-size: 0.9rem;
}

/* Results body grid list definitions */
.results-body {
  flex: 1;
  display: flex;
  flex-direction: column;
}

/* Spinner loader styles */
.loader-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 4rem 0;
  gap: 1rem;
  color: #94a3b8;
}
.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid rgba(45, 212, 191, 0.1);
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

.no-results {
  text-align: center;
  padding: 5rem 0;
  color: #64748b;
}
.info-icon {
  font-size: 3.5rem;
  display: block;
  margin-bottom: 1rem;
}
.no-results h3 {
  color: #f1f3f9;
  margin-bottom: 0.5rem;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

/* Result card glass */
.result-card-glass {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  transition: all 0.25s ease;
}
.result-card-glass:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(99, 102, 241, 0.3);
}

.card-header-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.type-capsule {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
}
.type-capsule.task { background: rgba(59, 130, 246, 0.15); color: #60a5fa; }
.type-capsule.reminder { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
.type-capsule.note { background: rgba(16, 185, 129, 0.15); color: #34d399; }
.type-capsule.voice { background: rgba(236, 72, 153, 0.15); color: #f472b6; }

.score-badge {
  font-size: 0.75rem;
  color: #94a3b8;
  background: rgba(255, 255, 255, 0.03);
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
}

.card-title {
  font-size: 1.2rem;
  font-weight: 700;
  margin: 0;
}
.card-desc {
  font-size: 0.95rem;
  color: #cbd5e1;
  line-height: 1.5;
  margin: 0;
}

/* Card details footers */
.card-footer-meta {
  border-top: 1px solid rgba(255, 255, 255, 0.04);
  padding-top: 0.75rem;
  margin-top: 0.25rem;
}
.meta-element {
  font-size: 0.8rem;
  color: #94a3b8;
  margin-right: 1.5rem;
}
.meta-element strong {
  color: #cbd5e1;
}

.player-mini {
  width: 100%;
  max-width: 320px;
  height: 32px;
  background: transparent;
  outline: none;
}

.results-title-header {
  font-size: 1.1rem;
  color: #94a3b8;
  margin: 0.5rem 0 1.25rem 0;
  font-weight: 600;
  text-align: left;
}

/* Transitions animation */
.slide-fade-enter-active {
  transition: all 0.3s ease-out;
}
.slide-fade-leave-active {
  transition: all 0.2s cubic-bezier(1, 0.5, 0.8, 1);
}
.slide-fade-enter-from,
.slide-fade-leave-to {
  transform: translateY(-10px);
  opacity: 0;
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
  .search-page-wrap {
    margin: 1rem;
    max-width: 100%;
  }
}

@media (max-width: 900px) {
  .search-header {
    padding: 1.2rem 1.5rem;
  }
  .navigation-group {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .search-page-wrap {
    margin: 0;
    min-height: 100dvh;
    border-radius: 0;
    border: none;
  }
}

@media (max-width: 768px) {
  .search-main-container {
    padding: 1rem !important;
  }
  .search-panel {
    padding: 1.25rem !important;
    min-height: calc(100dvh - 120px);
  }
  .results-body {
    padding-top: 0.5rem;
  }
  .search-input-wrapper {
    flex-direction: column;
    gap: 0.75rem;
  }
  .btn-search-trigger {
    padding: 0.8rem !important;
    width: 100%;
  }
  .filters-toolbar {
    flex-direction: column;
    align-items: stretch;
    gap: 1rem;
  }
  .filter-group {
    justify-content: space-between;
  }
  .btn-toggle-adv {
    text-align: right;
  }
}
</style>
