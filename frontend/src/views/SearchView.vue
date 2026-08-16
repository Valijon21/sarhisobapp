<template>
  <div class="search-page-wrap">
    <!-- Header -->
    <header class="search-header">
      <div class="logo-area" @click="$router.push('/')">
        <h1 class="logo">Sarhisob</h1>
        <span class="badge">Aqlli Qidiruv</span>
      </div>
      <div class="navigation-group">
        <router-link to="/" class="nav-link">Boshqaruv (Dashboard)</router-link>
        <router-link to="/calendar" class="nav-link">Taqvim (Calendar)</router-link>
        <router-link to="/habits" class="nav-link">Odatlar (Habits)</router-link>
        <router-link to="/notes" class="nav-link">Eslatmalar (Notes)</router-link>
        <router-link to="/ai-assistant" class="nav-link">AI Assistant</router-link>
        <router-link to="/analytics" class="nav-link">Statistika (Analytics)</router-link>
      </div>
    </header>

    <!-- Main Content -->
    <main class="search-main-container">
      <div class="search-panel card-glass">

        <!-- Search bar panel -->
        <div class="search-input-wrapper">
          <input
            type="text"
            v-model="query"
            placeholder="Qidiruv so'zini kiriting..."
            class="input-search"
            @input="debounceSearch"
            @keyup.enter="performSearch"
          />
          <button class="btn-search-trigger" @click="performSearch">🔍 Qidiruv</button>
        </div>

        <!-- Filter bar toolbar -->
        <div class="filters-toolbar">
          <div class="filter-group">
            <label>Turi:</label>
            <select v-model="itemType" @change="performSearch" class="select-filter">
              <option value="all">Barchasi</option>
              <option value="tasks">Vazifalar</option>
              <option value="reminders">Eslatmalar (Reminders)</option>
              <option value="notes">Eslatmalar (Notes)</option>
              <option value="voice">Ovozlar</option>
            </select>
          </div>

          <!-- Advanced collapse options trigger -->
          <button class="btn-toggle-adv" @click="toggleAdvanced">
            {{ showAdvanced ? "Filtrlarni yopish 🔼" : "Kengaytirilgan filtrlar 🔽" }}
          </button>
        </div>

        <!-- Advanced Filter contents -->
        <transition name="slide-fade">
          <div class="advanced-filter-panel" v-if="showAdvanced">
            <!-- Priority (Only tasks) -->
            <div class="adv-col" v-if="itemType === 'all' || itemType === 'tasks'">
              <label>Muhimlik darajasi:</label>
              <select v-model="priority" @change="performSearch" class="select-filter-sub">
                <option value="">Barchasi</option>
                <option value="low">Past</option>
                <option value="medium">O'rta</option>
                <option value="high">Yuqori</option>
                <option value="urgent">Shoshilinch</option>
              </select>
            </div>

            <!-- Status (Only tasks) -->
            <div class="adv-col" v-if="itemType === 'all' || itemType === 'tasks'">
              <label>Holati:</label>
              <select v-model="status" @change="performSearch" class="select-filter-sub">
                <option value="">Barchasi</option>
                <option value="pending">Kutilmoqda</option>
                <option value="in_progress">Jarayonda</option>
                <option value="completed">Bajarildi</option>
              </select>
            </div>

            <!-- Date limits -->
            <div class="adv-col">
              <label>Boshlanish sanasi:</label>
              <input type="datetime-local" v-model="startDate" @change="performSearch" class="input-date-sub" />
            </div>

            <div class="adv-col">
              <label>Tugash sanasi:</label>
              <input type="datetime-local" v-model="endDate" @change="performSearch" class="input-date-sub" />
            </div>
          </div>
        </transition>

        <!-- Search Results Grid Feed -->
        <div class="results-body">
          <div class="loader-wrap" v-if="loading">
            <span class="spinner"></span>
            <p>Qidirilmoqda...</p>
          </div>

          <div class="no-results" v-else-if="results.length === 0">
            <span class="info-icon">💡</span>
            <h3>Natijalar topilmadi.</h3>
            <p>Qidiruv parametrlari yoki boshqa kalit so'zni tekshirib ko'ring.</p>
          </div>

          <div class="results-list" v-else>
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
                <span class="type-capsule" :class="item.type">{{ getTypeLabel(item.type) }}</span>
                <span class="score-badge">Moslik darajasi: {{ item.score * 10 }}%</span>
              </div>

              <!-- Title / Content -->
              <h3 class="card-title">{{ item.title }}</h3>
              <p class="card-desc" v-if="item.description">{{ item.description }}</p>

              <!-- Card specific metas -->
              <div class="card-footer-meta">
                <div v-if="item.type === 'task'" class="task-details">
                  <span class="meta-element">Prioritet: <strong>{{ item.meta.priority }}</strong></span>
                  <span class="meta-element">Holat: <strong>{{ item.meta.status }}</strong></span>
                  <span class="meta-element" v-if="item.meta.due_at">Muddati: {{ formatDate(item.meta.due_at) }}</span>
                </div>
                <div v-else-if="item.type === 'reminder'" class="reminder-details">
                  <span class="meta-element" v-if="item.meta.remind_at">Signal vaqti: {{ formatDate(item.meta.remind_at) }}</span>
                  <span class="meta-element">Holat: <strong>{{ item.meta.status }}</strong></span>
                </div>
                <div v-else-if="item.type === 'note'" class="note-details">
                  <span class="meta-element">Yaratilgan: {{ formatDate(item.meta.updated_at) }}</span>
                </div>
                <div v-else-if="item.type === 'voice'" class="voice-details">
                  <audio :src="item.meta.file_url" controls class="player-mini"></audio>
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

export default {
  name: 'SearchView',
  data() {
    return {
      query: '',
      itemType: 'all',
      showAdvanced: false,
      priority: '',
      status: '',
      startDate: '',
      endDate: '',
      results: [],
      loading: false,
      debounceTimer: null
    };
  },
  methods: {
    getHeaders() {
      const token = localStorage.getItem('access_token') || localStorage.getItem('access');
      return token ? { Authorization: `Bearer ${token}` } : {};
    },
    debounceSearch() {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = setTimeout(() => {
        this.performSearch();
      }, 400);
    },
    async performSearch() {
      this.loading = true;
      try {
        const headers = this.getHeaders();
        const params = {
          q: this.query,
          type: this.itemType
        };

        if (this.priority) params.priority = this.priority;
        if (this.status) params.status = this.status;
        if (this.startDate) params.start_date = new Date(this.startDate).toISOString();
        if (this.endDate) params.end_date = new Date(this.endDate).toISOString();

        const res = await axios.get('/api/v1/search/', { headers, params });
        this.results = res.data;
      } catch (err) {
        console.error('Unified Search error:', err);
      } finally {
        this.loading = false;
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
  },
  created() {
    this.performSearch();
  }
};
</script>

<style scoped>
.search-page-wrap {
  min-height: 100vh;
  background: radial-gradient(circle at 10% 20%, rgb(15, 12, 28) 0%, rgb(3, 1, 6) 90%);
  color: #f1f3f9;
  font-family: 'Outfit', sans-serif;
  display: flex;
  flex-direction: column;
}

/* Header style styling */
.search-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem 3rem;
  background: rgba(15, 12, 28, 0.4);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}
.logo-area {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
}
.logo {
  font-size: 1.8rem;
  font-weight: 800;
  letter-spacing: -0.5px;
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.badge {
  background: rgba(45, 212, 191, 0.15);
  color: #38bdf8;
  padding: 0.25rem 0.5rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  border: 1px solid rgba(45, 212, 191, 0.3);
}
.navigation-group {
  display: flex;
  gap: 1.5rem;
}
.nav-link {
  color: #94a3b8;
  text-decoration: none;
  font-size: 0.95rem;
  font-weight: 500;
  transition: all 0.3s ease;
  padding: 0.5rem 1rem;
  border-radius: 8px;
}
.nav-link:hover, .nav-link.router-link-exact-active {
  color: #fff;
  background: rgba(255, 255, 255, 0.05);
}

/* Main Container Workspace */
.search-main-container {
  flex: 1;
  display: flex;
  justify-content: center;
  padding: 2rem 3rem;
  box-sizing: border-box;
}

.search-panel {
  width: 100%;
  max-width: 1000px;
  min-height: calc(100vh - 180px);
  padding: 2.5rem;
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

/* Responsive Styles */
@media (max-width: 900px) {
  .search-header {
    flex-direction: column;
    align-items: stretch;
    gap: 1rem;
    padding: 1rem;
  }
  .logo-area {
    justify-content: center;
  }
  .navigation-group {
    display: flex;
    overflow-x: auto;
    white-space: nowrap;
    gap: 0.75rem;
    padding-bottom: 0.5rem;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
  }
  .navigation-group::-webkit-scrollbar {
    display: none;
  }
  .nav-link {
    flex-shrink: 0;
  }
}

@media (max-width: 768px) {
  .search-main-container {
    padding: 1rem !important;
  }
  .search-panel {
    padding: 1.25rem !important;
    min-height: calc(100vh - 120px);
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
