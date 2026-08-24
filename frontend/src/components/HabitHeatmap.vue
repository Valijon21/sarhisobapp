<template>
  <div class="habit-heatmap-card">
    <div class="heatmap-header">
      <div class="header-title">
        <Sparkles class="sparkle-icon" />
        <h3>Odatlar faolligi (Heatmap)</h3>
      </div>
      <div class="heatmap-stats">
        <span class="stat-badge streak-badge">
          🔥 {{ currentStreak }} kunlik zanjir
        </span>
        <span class="stat-badge total-badge">
          ✅ {{ totalCompletions }} ta bajarildi
        </span>
      </div>
    </div>

    <div
      v-if="loading"
      class="heatmap-skeleton"
    >
      <div class="skeleton-bar" />
    </div>

    <div
      v-else
      class="heatmap-container"
    >
      <div class="grid-wrapper">
        <div 
          v-for="(day, index) in heatmapData" 
          :key="index"
          class="day-cell"
          :class="['level-' + day.level]"
          :title="day.date + ': ' + day.count + ' ta odat bajarildi'"
        />
      </div>
      <div class="heatmap-legend">
        <span>Kam</span>
        <div class="legend-cell level-0" />
        <div class="legend-cell level-1" />
        <div class="legend-cell level-2" />
        <div class="legend-cell level-3" />
        <div class="legend-cell level-4" />
        <span>Ko'p</span>
      </div>
    </div>
  </div>
</template>

<script>
import { Sparkles } from 'lucide-vue-next'
import axios from 'axios'

export default {
  name: 'HabitHeatmap',
  components: { Sparkles },
  data() {
    return {
      loading: true,
      heatmapData: [],
      totalCompletions: 0,
      currentStreak: 0
    }
  },
  mounted() {
    this.fetchHeatmap()
  },
  methods: {
    async fetchHeatmap() {
      try {
        const response = await axios.get('/api/v1/habits/heatmap/')
        this.heatmapData = response.data.heatmap || []
        this.totalCompletions = response.data.total_completions || 0
        this.currentStreak = response.data.current_streak || 0
      } catch (err) {
        console.error('Heatmap yuklashda xatolik:', err)
      } finally {
        this.loading = false
      }
    }
  }
}
</script>


<style scoped>
.habit-heatmap-card {
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  padding: 1.25rem 1.5rem;
  margin-bottom: 1.5rem;
  backdrop-filter: blur(12px);
}

.heatmap-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #f8fafc;
}

.sparkle-icon {
  width: 20px;
  height: 20px;
  color: #38bdf8;
}

.header-title h3 {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 600;
}

.heatmap-stats {
  display: flex;
  gap: 0.75rem;
}

.stat-badge {
  padding: 0.3rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 600;
}

.streak-badge {
  background: rgba(245, 158, 11, 0.15);
  border: 1px solid rgba(245, 158, 11, 0.3);
  color: #fbbf24;
}

.total-badge {
  background: rgba(16, 185, 129, 0.15);
  border: 1px solid rgba(16, 185, 129, 0.3);
  color: #34d399;
}

.heatmap-container {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.grid-wrapper {
  display: grid;
  grid-template-rows: repeat(7, 12px);
  grid-auto-flow: column;
  gap: 4px;
  overflow-x: auto;
  padding-bottom: 0.5rem;
}

.day-cell {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  transition: transform 0.15s ease, filter 0.15s ease;
}

.day-cell:hover {
  transform: scale(1.3);
  z-index: 10;
}

.level-0 { background: rgba(255, 255, 255, 0.06); }
.level-1 { background: #0e4429; }
.level-2 { background: #006d32; }
.level-3 { background: #26a641; }
.level-4 { background: #39d353; }

.heatmap-legend {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
  font-size: 0.75rem;
  color: #94a3b8;
}

.legend-cell {
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.heatmap-skeleton {
  height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.skeleton-bar {
  width: 100%;
  height: 60px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 8px;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 0.8; }
}
</style>
