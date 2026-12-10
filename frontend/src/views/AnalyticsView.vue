<template>
  <div class="analytics-view">
    <!-- Main Container -->
    <main class="analytics-main-container">
      <div class="analytics-panel">
        <!-- Filters header area -->
        <div class="analytics-panel-header">
          <h2 class="panel-title">
            Statistika & Hisobotlar
          </h2>
          <div class="range-selector">
            <button
              class="range-btn"
              :class="{ active: range === 'week' }"
              @click="setRange('week')"
            >
              Haftalik
            </button>
            <button
              class="range-btn"
              :class="{ active: range === 'month' }"
              @click="setRange('month')"
            >
              Oylik
            </button>
          </div>
        </div>

        <!-- Loading state skeleton -->
        <div
          v-if="loading"
          style="padding: 1rem 0;"
        >
          <div class="kpi-grid">
            <SkeletonCard height="130px" />
            <SkeletonCard height="130px" />
            <SkeletonCard height="130px" />
            <SkeletonCard height="130px" />
          </div>
          <div class="bottom-stats-grid">
            <SkeletonCard height="320px" />
            <SkeletonCard height="320px" />
          </div>
        </div>

        <div
          v-else-if="stats"
          class="analytics-content"
        >
          <!-- Top Grid (Progress Rings & Main KPI Cards) -->
          <div class="kpi-grid">
            <!-- Tasks completions glass card -->
            <div class="kpi-card stats-glass">
              <div class="kpi-detail">
                <h3>Vazifalar</h3>
                <div class="kpi-score">
                  {{ stats.tasks.completed }} / {{ stats.tasks.total }}
                </div>
                <p class="kpi-subtext">
                  Bajarilgan vazifalar
                </p>
                <div class="kpi-info-row">
                  <span>Jarayonda: {{ stats.tasks.in_progress }}</span>
                  <span>Muddati o'tgan: <strong class="text-danger">{{ stats.tasks.overdue }}</strong></span>
                </div>
              </div>
              <div class="progress-ring-wrapper">
                <svg
                  class="ring-svg"
                  width="100"
                  height="100"
                >
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    class="ring-bg"
                  />
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    class="ring-progress"
                    :stroke-dasharray="251.2"
                    :stroke-dashoffset="251.2 - (251.2 * stats.tasks.completion_rate / 100)"
                  />
                </svg>
                <span class="ring-percentage">{{ stats.tasks.completion_rate }}%</span>
              </div>
            </div>

            <!-- Habits completions glass card -->
            <div class="kpi-card stats-glass">
              <div class="kpi-detail">
                <h3>Odatlar muvofiqligi</h3>
                <div class="kpi-score">
                  {{ stats.habits.completions_in_range }} marta
                </div>
                <p class="kpi-subtext">
                  Odatlar bajarilishi (compliance)
                </p>
                <div class="kpi-info-row">
                  <span>Jami odatlar: {{ stats.habits.active_count }} ta</span>
                </div>
              </div>
              <div class="progress-ring-wrapper">
                <svg
                  class="ring-svg"
                  width="100"
                  height="100"
                >
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    class="ring-bg ring-bg-green"
                  />
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    class="ring-progress ring-progress-green"
                    :stroke-dasharray="251.2"
                    :stroke-dashoffset="251.2 - (251.2 * stats.habits.compliance_rate / 100)"
                  />
                </svg>
                <span class="ring-percentage">{{ stats.habits.compliance_rate }}%</span>
              </div>
            </div>
          </div>

          <!-- Sun'iy Intellekt Tahlili va Tavsiyalar -->
          <div class="ai-insights-section stats-glass">
            <div class="ai-insights-header">
              <div class="ai-header-title">
                <span class="ai-spark-icon">✨</span>
                <h3>AI Diagnostika & Tavsiyalar</h3>
              </div>
              <button 
                class="btn-refresh-insights" 
                @click="fetchAIInsights(true)" 
                :disabled="loadingInsights"
                title="Qayta tahlil qilish"
              >
                <span v-if="loadingInsights" class="btn-refresh-spinner"></span>
                <span v-else>🔄</span>
              </button>
            </div>
            
            <div v-if="loadingInsights" class="ai-insights-loading">
              <div class="skeleton-line shadow-pulse" style="width: 90%; height: 16px; margin-bottom: 8px;" />
              <div class="skeleton-line shadow-pulse" style="width: 95%; height: 16px; margin-bottom: 8px;" />
              <div class="skeleton-line shadow-pulse" style="width: 75%; height: 16px; margin-bottom: 8px;" />
              <p class="loading-label">Gemini AI ma'lumotlarni tahlil qilmoqda...</p>
            </div>
            
            <div v-else-if="aiInsights" class="ai-insights-body">
              <div class="insights-markdown">
                <component
                  :is="line.tag"
                  v-for="(line, index) in formattedAIInsights"
                  :key="index"
                  :class="line.style"
                >
                  <template
                    v-for="(part, partIndex) in line.parts"
                    :key="partIndex"
                  >
                    <strong v-if="partIndex % 2">{{ part }}</strong>
                    <template v-else>
                      {{ part }}
                    </template>
                  </template>
                </component>
              </div>
            </div>
            
            <div v-else class="ai-insights-empty">
              <p>AI diagnostika hisoboti yuklanmadi.</p>
              <button class="btn-load-insights" @click="fetchAIInsights(false)">
                Hisobotni yuklash
              </button>
            </div>
          </div>

          <!-- Middle Line Chart (SVG based) -->
          <div class="chart-section stats-glass">
            <h3 class="section-subtitle">
              Kunlik Bajarilish Tarixi
            </h3>
            <div class="chart-container">
              <!-- Grid and line path drawing -->
              <svg
                class="trend-chart-svg"
                viewBox="0 0 800 250"
              >
                <!-- Gradients defs -->
                <defs>
                  <linearGradient
                    id="tasksGrad"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stop-color="#818cf8"
                      stop-opacity="0.3"
                    />
                    <stop
                      offset="100%"
                      stop-color="#818cf8"
                      stop-opacity="0.0"
                    />
                  </linearGradient>
                  <linearGradient
                    id="habitsGrad"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stop-color="#34d399"
                      stop-opacity="0.3"
                    />
                    <stop
                      offset="100%"
                      stop-color="#34d399"
                      stop-opacity="0.0"
                    />
                  </linearGradient>
                </defs>

                <!-- Grid lines -->
                <line
                  x1="50"
                  y1="30"
                  x2="750"
                  y2="30"
                  class="grid-line"
                />
                <line
                  x1="50"
                  y1="90"
                  x2="750"
                  y2="90"
                  class="grid-line"
                />
                <line
                  x1="50"
                  y1="150"
                  x2="750"
                  y2="150"
                  class="grid-line"
                />
                <line
                  x1="50"
                  y1="210"
                  x2="750"
                  y2="210"
                  class="grid-line-bottom"
                />

                <!-- Tasks Area & Path lines -->
                <path
                  :d="tasksAreaPath"
                  class="chart-area tasks-area"
                />
                <path
                  :d="tasksLinePath"
                  class="chart-stroke tasks-stroke"
                />

                <!-- Habits Area & Path lines -->
                <path
                  :d="habitsAreaPath"
                  class="chart-area habits-area"
                />
                <path
                  :d="habitsLinePath"
                  class="chart-stroke habits-stroke"
                />

                <!-- Interactive Data points / dots -->
                <circle
                  v-for="(pt, idx) in chartPoints"
                  :key="'tasks-'+idx"
                  :cx="pt.x"
                  :cy="pt.tasksY"
                  r="5"
                  class="chart-dot tasks-dot"
                />

                <circle
                  v-for="(pt, idx) in chartPoints"
                  :key="'habits-'+idx"
                  :cx="pt.x"
                  :cy="pt.habitsY"
                  r="5"
                  class="chart-dot habits-dot"
                />

                <!-- X Axis Text Tags -->
                <text
                  v-for="(pt, idx) in filterXLabels(chartPoints)"
                  :key="'lbl-'+idx"
                  :x="pt.x"
                  y="235"
                  class="chart-label-text"
                  text-anchor="middle"
                >
                  {{ pt.label }}
                </text>
              </svg>
            </div>

            <!-- Chart Legends -->
            <div class="chart-legend-row">
              <span class="legend-item"><span class="legend-color tasks-color-box" /> Bajarilgan Vazifalar</span>
              <span class="legend-item"><span class="legend-color habits-color-box" /> Odatlar Muvofiqligi</span>
            </div>
          </div>

          <!-- Bottom Grid: Reminders and streaks details -->
          <div class="bottom-stats-grid">
            <!-- Reminders omissions list -->
            <div class="bottom-stats-card stats-glass">
              <h3>Eslatkichlar</h3>
              <div class="reminder-kpis">
                <div class="rem-kpi-item">
                  <span class="kpi-num">{{ stats.reminders.triggered_total }}</span>
                  <span class="kpi-lbl">Chalinganlar</span>
                </div>
                <div class="rem-kpi-item">
                  <span class="kpi-num text-danger">{{ stats.reminders.missed }}</span>
                  <span class="kpi-lbl">O'tkazib yuborilgan</span>
                </div>
                <div class="rem-kpi-item">
                  <span class="kpi-num">{{ stats.reminders.snoozed }}</span>
                  <span class="kpi-lbl">Kechiktirilganlar</span>
                </div>
              </div>
              <div class="missed-gauge-row">
                <span class="gauge-label">O'tkazib yuborish darajasi (miss rate):</span>
                <strong :class="{ 'text-danger': stats.reminders.miss_rate > 30 }">{{ stats.reminders.miss_rate }}%</strong>
              </div>
              <!-- Mini progress bar -->
              <div class="progress-bar-wrap">
                <div
                  class="progress-bar-fill"
                  :style="{ width: stats.reminders.miss_rate + '%', background: '#ef4444' }"
                />
              </div>
            </div>

            <!-- Habit streaks list -->
            <div class="bottom-stats-card stats-glass">
              <h3>Odatlar Seriyalari (Streaks)</h3>
              <div
                v-if="stats.habits.streaks.length > 0"
                class="streaks-list-wrapper"
              >
                <div
                  v-for="h in stats.habits.streaks"
                  :key="h.id"
                  class="streak-item-row"
                >
                  <span class="h-title">{{ h.title }}</span>
                  <div class="h-streak-badge">
                    🔥 <span>{{ h.streak_count }} kun</span>
                  </div>
                </div>
              </div>
              <div
                v-else
                class="empty-streaks"
              >
                Aktiv odatlar mavjud emas.
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios'
import SkeletonCard from '../components/SkeletonCard.vue'

export default {
  name: 'AnalyticsView',
  components: { SkeletonCard },
  data() {
    return {
      range: 'week',
      stats: null,
      loading: false,
      aiInsights: null,
      loadingInsights: false
    };
  },
  computed: {
    formattedAIInsights() {
      return (this.aiInsights || '').split(/\r?\n/).map(line => line.trim()).filter(Boolean).map(line => {
        const heading = line.match(/^#{1,3}\s+(.+)$/);
        const bullet = line.match(/^[-*]\s+(.+)$/);
        const text = heading?.[1] || bullet?.[1] || line;
        return {
          tag: heading ? 'h4' : 'p',
          style: heading ? 'insight-h' : bullet ? 'insight-li' : 'insight-p',
          parts: text.split(/\*\*([^*]+)\*\*/g)
        };
      });
    },
    chartPoints() {
      if (!this.stats || !this.stats.daily_history.length) return [];
      const history = this.stats.daily_history;
      const count = history.length;

      const xStart = 50;
      const xEnd = 750;
      const yBottom = 210;
      const yTop = 30;

      let maxVal = 1;
      history.forEach(d => {
        if (d.completed_tasks > maxVal) maxVal = d.completed_tasks;
        if (d.completed_habits > maxVal) maxVal = d.completed_habits;
      });

      return history.map((day, idx) => {
        const x = xStart + (idx * (xEnd - xStart)) / (count - 1);

        const tasksY = yBottom - ((day.completed_tasks / maxVal) * (yBottom - yTop));
        const habitsY = yBottom - ((day.completed_habits / maxVal) * (yBottom - yTop));

        return {
          x,
          tasksY,
          habitsY,
          label: day.display_date,
          completed_tasks: day.completed_tasks,
          completed_habits: day.completed_habits
        };
      });
    },
    tasksLinePath() {
      const pts = this.chartPoints;
      if (!pts.length) return '';
      return 'M ' + pts.map(p => `${p.x} ${p.tasksY}`).join(' L ');
    },
    tasksAreaPath() {
      const pts = this.chartPoints;
      if (!pts.length) return '';
      const lineStr = pts.map(p => `${p.x} ${p.tasksY}`).join(' L ');
      return `M ${pts[0].x} 210 L ` + lineStr + ` L ${pts[pts.length - 1].x} 210 Z`;
    },
    habitsLinePath() {
      const pts = this.chartPoints;
      if (!pts.length) return '';
      return 'M ' + pts.map(p => `${p.x} ${p.habitsY}`).join(' L ');
    },
    habitsAreaPath() {
      const pts = this.chartPoints;
      if (!pts.length) return '';
      const lineStr = pts.map(p => `${p.x} ${p.habitsY}`).join(' L ');
      return `M ${pts[0].x} 210 L ` + lineStr + ` L ${pts[pts.length - 1].x} 210 Z`;
    }
  },
  created() {
    this.fetchStats();
    this.fetchAIInsights();
  },
  methods: {
    async fetchStats() {
      this.loading = true
      try {
        const res = await axios.get('/api/v1/analytics/stats/', {
          params: { range: this.range }
        })
        this.stats = res.data
      } catch (err) {
        console.error('Error fetching productivity analytics stats:', err)
      } finally {
        this.loading = false
      }
    },
    async fetchAIInsights(refresh = false) {
      this.loadingInsights = true
      try {
        const params = { range: this.range }
        if (refresh) {
          params.force = '1'
        }
        const res = await axios.get('/api/v1/analytics/ai-insights/', { params })
        this.aiInsights = res.data.insights
      } catch (err) {
        console.error('Error fetching AI analytics insights:', err)
        this.aiInsights = null
      } finally {
        this.loadingInsights = false
      }
    },
    setRange(r) {
      if (this.range === r) return;
      this.range = r;
      this.fetchStats();
      this.fetchAIInsights();
    },
    filterXLabels(points) {
      if (this.range === 'month') {
        return points.filter((p, idx) => idx % 4 === 0);
      }
      return points;
    }
  }
};
</script>

<style scoped>
.analytics-page-wrap {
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
.analytics-header {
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
.analytics-main-container {
  flex: 1;
  display: flex;
  justify-content: center;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.analytics-panel {
  width: 100%;
  max-width: 1200px;
  min-height: calc(100vh - 200px);
  padding: 1.5rem 0rem;
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.analytics-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 1.25rem;
}
.panel-title {
  font-size: 1.6rem;
  font-weight: 700;
  margin: 0;
}

/* Toggle range selector selectors */
.range-selector {
  display: flex;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.05);
  padding: 0.25rem;
  border-radius: 8px;
}
.range-btn {
  background: transparent;
  color: #94a3b8;
  border: none;
  font-size: 0.88rem;
  font-weight: 600;
  padding: 0.5rem 1.25rem;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}
.range-btn.active {
  background: #6366f1;
  color: #fff;
  box-shadow: 0 2px 10px rgba(99, 102, 241, 0.25);
}

/* Loader spinner styles */
.loader-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 5rem 0;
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

.analytics-content {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

/* Top Progress KPI Section */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 1.5rem;
}
.stats-glass {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 16px;
  padding: 1.5rem;
}
.kpi-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.kpi-detail h3 {
  font-size: 1.1rem;
  color: #94a3b8;
  margin: 0 0 0.5rem 0;
  font-weight: 500;
}
.kpi-score {
  font-size: 2rem;
  font-weight: 800;
  color: #fff;
}
.kpi-subtext {
  font-size: 0.85rem;
  color: #64748b;
  margin: 0.25rem 0 1rem 0;
}
.kpi-info-row {
  display: flex;
  gap: 1.5rem;
  font-size: 0.85rem;
  color: #cbd5e1;
}
.text-danger {
  color: #f87171 !important;
}

.progress-ring-wrapper {
  position: relative;
  width: 100px;
  height: 100px;
}
.ring-svg {
  transform: rotate(-90deg);
}
.ring-bg {
  fill: none;
  stroke: rgba(99, 102, 241, 0.1);
  stroke-width: 8;
}
.ring-bg-green {
  stroke: rgba(52, 211, 153, 0.1);
}
.ring-progress {
  fill: none;
  stroke: #6366f1;
  stroke-width: 8;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.6s ease;
}
.ring-progress-green {
  stroke: #34d399;
}
.ring-percentage {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 0.95rem;
  font-weight: 700;
  color: #fff;
}

/* SVG Chart Section styling */
.chart-section {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}
.section-subtitle {
  font-size: 1.2rem;
  font-weight: 600;
  margin: 0;
}
.chart-container {
  width: 100%;
}
.trend-chart-svg {
  width: 100%;
  height: auto;
  overflow: visible;
}
.grid-line {
  stroke: rgba(255, 255, 255, 0.03);
  stroke-width: 1;
}
.grid-line-bottom {
  stroke: rgba(255, 255, 255, 0.08);
  stroke-width: 1.5;
}

.chart-stroke {
  fill: none;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.tasks-stroke {
  stroke: #818cf8;
}
.habits-stroke {
  stroke: #34d399;
}

.chart-area {
  stroke: none;
}
.tasks-area {
  fill: url(#tasksGrad);
}
.habits-area {
  fill: url(#habitsGrad);
}

.chart-dot {
  stroke-width: 2.5;
  stroke: #0c0a18;
}
.tasks-dot {
  fill: #818cf8;
}
.habits-dot {
  fill: #34d399;
}

.chart-label-text {
  font-size: 0.75rem;
  fill: #64748b;
  font-weight: 500;
}

.chart-legend-row {
  display: flex;
  gap: 2rem;
  margin-top: 0.5rem;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: #cbd5e1;
}
.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 3px;
}
.tasks-color-box { background: #818cf8; }
.habits-color-box { background: #34d399; }

/* Bottom Grid for Omissions & habits streaks */
.bottom-stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 1.5rem;
}
.bottom-stats-card {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}
.bottom-stats-card h3 {
  font-size: 1.15rem;
  font-weight: 600;
  margin: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  padding-bottom: 0.75rem;
}

.reminder-kpis {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
}
.rem-kpi-item {
  display: flex;
  flex-direction: column;
  background: rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.02);
  border-radius: 8px;
  padding: 0.75rem;
  text-align: center;
}
.kpi-num {
  font-size: 1.4rem;
  font-weight: 700;
  color: #fff;
}
.kpi-lbl {
  font-size: 0.7rem;
  color: #94a3b8;
  margin-top: 0.25rem;
}

.missed-gauge-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.88rem;
  color: #cbd5e1;
}
.progress-bar-wrap {
  width: 100%;
  height: 6px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
  overflow: hidden;
}
.progress-bar-fill {
  height: 100%;
  border-radius: 4px;
}

/* Habit streaks rows list styling */
.streaks-list-wrapper {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
.streak-item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.03);
  padding: 0.75rem 1rem;
  border-radius: 10px;
}
.h-title {
  font-size: 0.95rem;
  font-weight: 500;
  color: #e2e8f0;
}
.h-streak-badge {
  background: rgba(249, 115, 22, 0.15);
  border: 1px solid rgba(249, 115, 22, 0.3);
  color: #fdba74;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
}
.empty-streaks {
  text-align: center;
  padding: 2rem 0;
  color: #64748b;
  font-size: 0.9rem;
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
@media (max-width: 900px) {
  .analytics-header {
    padding: 1.2rem 1.5rem;
  }
  .navigation-group {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .analytics-page-wrap {
    margin: 0 !important;
    min-height: 100dvh;
    border-radius: 0 !important;
    border: none;
  }
}

@media (max-width: 768px) {
  .analytics-main-container {
    padding: 0.75rem !important;
  }
  .analytics-panel {
    padding: 1.25rem !important;
  }
  .analytics-panel-header {
    flex-direction: column;
    align-items: stretch;
    gap: 1rem;
  }
  .range-selector {
    justify-content: center;
  }
  .kpi-grid {
    grid-template-columns: 1fr !important;
  }
  .bottom-stats-grid {
    grid-template-columns: 1fr !important;
  }
  .reminder-kpis {
    grid-template-columns: repeat(2, 1fr) !important;
  }
  .chart-section {
    padding: 1rem !important;
  }
  .chart-legend-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }
}

@media (max-width: 480px) {
  .reminder-kpis {
    grid-template-columns: 1fr !important;
  }
}

/* AI Productivity Insights Styling */
.ai-insights-section {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding: 1.75rem;
  background: rgba(99, 102, 241, 0.02);
  border: 1px solid rgba(99, 102, 241, 0.08);
  box-shadow: inset 0 0 15px rgba(99, 102, 241, 0.01);
  position: relative;
  overflow: hidden;
}

/* Glass accent flare background */
.ai-insights-section::before {
  content: '';
  position: absolute;
  top: -80px;
  right: -80px;
  width: 160px;
  height: 160px;
  background: radial-gradient(circle, rgba(99, 102, 241, 0.15) 0%, transparent 70%);
  filter: blur(20px);
  pointer-events: none;
}

.ai-insights-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  padding-bottom: 0.75rem;
}

.ai-header-title {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.ai-header-title h3 {
  font-size: 1.2rem;
  font-weight: 700;
  margin: 0;
  background: linear-gradient(135deg, #a5b4fc, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.ai-spark-icon {
  font-size: 1.25rem;
  animation: float 2.5s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
}

.btn-refresh-insights {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.05);
  color: #a5b4fc;
  cursor: pointer;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  padding: 0;
  font-size: 0.95rem;
}

.btn-refresh-insights:hover:not(:disabled) {
  background: rgba(99, 102, 241, 0.1);
  border-color: rgba(99, 102, 241, 0.3);
  transform: rotate(180deg);
}

.btn-refresh-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(165, 180, 252, 0.2);
  border-top-color: #a5b4fc;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.ai-insights-loading {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 1rem 0;
}

.skeleton-line {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 4px;
}

.shadow-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 0.8; }
}

.loading-label {
  font-size: 0.85rem;
  color: #94a3b8;
  margin: 0.5rem 0 0 0;
  font-style: italic;
}

.ai-insights-body {
  margin-top: 0.5rem;
}

.insights-markdown {
  max-width: 65ch;
  line-height: 1.62;
  color: #cbd5e1;
  font-size: clamp(0.95rem, 1.5vw, 1.05rem);
}

/* Parsed styling elements */
.insights-markdown :deep(.insight-p) {
  margin-bottom: 1.25rem;
}

.insights-markdown :deep(.insight-h) {
  font-size: clamp(1.05rem, 1.8vw, 1.2rem);
  font-weight: 700;
  color: #f8fafc;
  margin: 1.5rem 0 0.75rem 0;
  display: flex;
  align-items: center;
}

.insights-markdown :deep(.insight-li) {
  list-style: none;
  position: relative;
  padding-left: 1.25rem;
  margin-bottom: 0.5rem;
}

.insights-markdown :deep(.insight-li::before) {
  content: "•";
  color: #818cf8;
  font-weight: bold;
  position: absolute;
  left: 0.25rem;
}

.ai-insights-empty {
  text-align: center;
  padding: 1.5rem 0;
  color: #64748b;
  font-size: 0.95rem;
}

.btn-load-insights {
  background: rgba(99, 102, 241, 0.1);
  border: 1px solid rgba(99, 102, 241, 0.3);
  color: #a5b4fc;
  padding: 0.5rem 1.25rem;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  margin-top: 0.75rem;
  transition: all 0.2s ease;
}

.btn-load-insights:hover {
  background: rgba(99, 102, 241, 0.2);
}
</style>
