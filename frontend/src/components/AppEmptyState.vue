<template>
  <div :class="['empty-state-wrapper', 'animate-fade-in', { compact }]">
    <div class="illustration-container">
      <!-- Tasks illustration -->
      <svg
        v-if="type === 'tasks'"
        width="160"
        height="160"
        viewBox="0 0 200 200"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient
            id="tasksGrad"
            x1="0%"
            y1="0%"
            x2="100%"
            y2="100%"
          >
            <stop
              offset="0%"
              stop-color="var(--c-tasks-start, #38bdf8)"
            />
            <stop
              offset="100%"
              stop-color="var(--c-tasks-end, #4f46e5)"
            />
          </linearGradient>
          <filter
            id="taskGlow"
            x="-20%"
            y="-20%"
            width="140%"
            height="140%"
          >
            <feGaussianBlur
              stdDeviation="8"
              result="blur"
            />
            <feComposite
              in="SourceGraphic"
              in2="blur"
              operator="over"
            />
          </filter>
        </defs>
        <!-- Background decorative grid / circles -->
        <circle
          cx="100"
          cy="100"
          r="70"
          stroke="rgba(255, 255, 255, 0.03)"
          stroke-width="2"
          stroke-dasharray="4 6"
        />
        <circle
          cx="100"
          cy="100"
          r="50"
          fill="rgba(56, 189, 248, 0.02)"
        />
        <!-- Floating shapes -->
        <circle
          cx="40"
          cy="65"
          r="5"
          fill="url(#tasksGrad)"
          opacity="0.4"
        />
        <circle
          cx="160"
          cy="135"
          r="7"
          fill="url(#tasksGrad)"
          opacity="0.3"
        />
        <!-- Main Document Board -->
        <rect
          x="55"
          y="45"
          width="90"
          height="110"
          rx="16"
          fill="rgba(30, 41, 59, 0.4)"
          stroke="rgba(255, 255, 255, 0.08)"
          stroke-width="2"
          style="backdrop-filter: blur(10px);"
        />
        <!-- Accent corner -->
        <path
          d="M125 45 H145 V65 Z"
          fill="url(#tasksGrad)"
          opacity="0.8"
        />
        <!-- Inner checklist rows -->
        <rect
          x="75"
          y="75"
          width="50"
          height="6"
          rx="3"
          fill="rgba(255, 255, 255, 0.1)"
        />
        <rect
          x="75"
          y="95"
          width="40"
          height="6"
          rx="3"
          fill="rgba(255, 255, 255, 0.1)"
        />
        <rect
          x="75"
          y="115"
          width="45"
          height="6"
          rx="3"
          fill="rgba(255, 255, 255, 0.1)"
        />
        <!-- Checkbox with checkmark -->
        <rect
          x="70"
          y="70"
          width="16"
          height="16"
          rx="4"
          fill="url(#tasksGrad)"
          filter="url(#taskGlow)"
        />
        <path
          d="M75 78 L78 81 L82 75"
          stroke="white"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>

      <!-- Habits illustration -->
      <svg
        v-else-if="type === 'habits'"
        width="160"
        height="160"
        viewBox="0 0 200 200"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient
            id="habitsGrad"
            x1="0%"
            y1="0%"
            x2="100%"
            y2="100%"
          >
            <stop
              offset="0%"
              stop-color="var(--c-habits-start, #34d399)"
            />
            <stop
              offset="100%"
              stop-color="var(--c-habits-end, #059669)"
            />
          </linearGradient>
          <filter
            id="habitGlow"
            x="-20%"
            y="-20%"
            width="140%"
            height="140%"
          >
            <feGaussianBlur
              stdDeviation="10"
              result="blur"
            />
            <feComposite
              in="SourceGraphic"
              in2="blur"
              operator="over"
            />
          </filter>
        </defs>
        <!-- Background circular orbits -->
        <circle
          cx="100"
          cy="110"
          r="60"
          stroke="rgba(255, 255, 255, 0.03)"
          stroke-width="1.5"
          stroke-dasharray="6 8"
        />
        <circle
          cx="100"
          cy="110"
          r="45"
          fill="rgba(52, 211, 153, 0.02)"
        />
        <!-- Sparkles -->
        <path
          d="M50 70 L52 75 L57 77 L52 79 L50 84 L48 79 L43 77 L48 75 Z"
          fill="url(#habitsGrad)"
          opacity="0.6"
        />
        <path
          d="M155 60 L156 63 L159 64 L156 65 L155 68 L154 65 L151 64 L154 63 Z"
          fill="url(#habitsGrad)"
          opacity="0.5"
        />
        <!-- Trophy & Flame Shape -->
        <path
          d="M70 120 C70 95 100 80 100 80 C100 80 130 95 130 120 C130 140 115 150 100 150 C85 150 70 140 70 120 Z"
          fill="rgba(30, 41, 59, 0.4)"
          stroke="rgba(255, 255, 255, 0.06)"
          stroke-width="2"
          style="backdrop-filter: blur(8px);"
        />
        <!-- Inner Flame core -->
        <path
          d="M85 125 C85 105 100 95 100 95 C100 95 115 105 115 125 C115 135 108 140 100 140 C92 140 85 135 85 125 Z"
          fill="url(#habitsGrad)"
          filter="url(#habitGlow)"
          opacity="0.9"
        />
        <!-- Base stand -->
        <path
          d="M80 160 H120"
          stroke="rgba(255, 255, 255, 0.15)"
          stroke-width="4"
          stroke-linecap="round"
        />
        <path
          d="M100 150 V160"
          stroke="rgba(255, 255, 255, 0.1)"
          stroke-width="4"
        />
      </svg>

      <!-- Notes illustration -->
      <svg
        v-else-if="type === 'notes'"
        width="160"
        height="160"
        viewBox="0 0 200 200"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient
            id="notesGrad"
            x1="0%"
            y1="0%"
            x2="100%"
            y2="100%"
          >
            <stop
              offset="0%"
              stop-color="var(--c-notes-start, #fbbf24)"
            />
            <stop
              offset="100%"
              stop-color="var(--c-notes-end, #d97706)"
            />
          </linearGradient>
          <filter
            id="notesGlow"
            x="-20%"
            y="-20%"
            width="140%"
            height="140%"
          >
            <feGaussianBlur
              stdDeviation="8"
              result="blur"
            />
            <feComposite
              in="SourceGraphic"
              in2="blur"
              operator="over"
            />
          </filter>
        </defs>
        <!-- Soundwaves background -->
        <path
          d="M30 100 Q40 85 50 100 T70 100"
          stroke="rgba(251, 191, 36, 0.1)"
          stroke-width="2"
          stroke-linecap="round"
        />
        <path
          d="M130 100 Q145 115 160 100 T180 100"
          stroke="rgba(251, 191, 36, 0.1)"
          stroke-width="2"
          stroke-linecap="round"
        />
        <!-- Orbits -->
        <circle
          cx="100"
          cy="100"
          r="55"
          stroke="rgba(255, 255, 255, 0.02)"
          stroke-width="1.5"
          stroke-dasharray="5 5"
        />
        <!-- Microphone silhouette -->
        <rect
          x="82"
          y="50"
          width="36"
          height="65"
          rx="18"
          fill="rgba(30, 41, 59, 0.4)"
          stroke="rgba(255, 255, 255, 0.08)"
          stroke-width="2"
          style="backdrop-filter: blur(10px);"
        />
        <!-- Microphone metallic core -->
        <rect
          x="88"
          y="56"
          width="24"
          height="35"
          rx="12"
          fill="url(#notesGrad)"
          filter="url(#notesGlow)"
          opacity="0.85"
        />
        <!-- U-stand -->
        <path
          d="M72 82 C72 110 128 110 128 82"
          stroke="rgba(255, 255, 255, 0.12)"
          stroke-width="3"
          stroke-linecap="round"
        />
        <path
          d="M100 110 V135"
          stroke="rgba(255, 255, 255, 0.12)"
          stroke-width="3"
        />
        <!-- Stand Base -->
        <rect
          x="80"
          y="135"
          width="40"
          height="6"
          rx="3"
          fill="rgba(255, 255, 255, 0.15)"
        />
      </svg>

      <!-- Search illustration -->
      <svg
        v-else
        width="160"
        height="160"
        viewBox="0 0 200 200"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient
            id="searchGrad"
            x1="0%"
            y1="0%"
            x2="100%"
            y2="100%"
          >
            <stop
              offset="0%"
              stop-color="var(--c-search-start, #c084fc)"
            />
            <stop
              offset="100%"
              stop-color="var(--c-search-end, #818cf8)"
            />
          </linearGradient>
          <filter
            id="searchGlow"
            x="-20%"
            y="-20%"
            width="140%"
            height="140%"
          >
            <feGaussianBlur
              stdDeviation="8"
              result="blur"
            />
            <feComposite
              in="SourceGraphic"
              in2="blur"
              operator="over"
            />
          </filter>
        </defs>
        <!-- Background grids -->
        <rect
          x="40"
          y="40"
          width="120"
          height="120"
          rx="12"
          stroke="rgba(255, 255, 255, 0.03)"
          stroke-width="1.5"
          stroke-dasharray="4 4"
        />
        <circle
          cx="100"
          cy="100"
          r="60"
          stroke="rgba(255, 255, 255, 0.02)"
          stroke-width="1.5"
        />
        <!-- Dotted page -->
        <rect
          x="65"
          y="55"
          width="70"
          height="90"
          rx="8"
          fill="rgba(30, 41, 59, 0.4)"
          stroke="rgba(255, 255, 255, 0.05)"
          stroke-width="2"
          style="backdrop-filter: blur(8px);"
        />
        <line
          x1="80"
          y1="75"
          x2="120"
          y2="75"
          stroke="rgba(255, 255, 255, 0.08)"
          stroke-width="3"
          stroke-linecap="round"
        />
        <line
          x1="80"
          y1="90"
          x2="110"
          y2="90"
          stroke="rgba(255, 255, 255, 0.08)"
          stroke-width="3"
          stroke-linecap="round"
        />
        <line
          x1="80"
          y1="105"
          x2="115"
          y2="105"
          stroke="rgba(255, 255, 255, 0.08)"
          stroke-width="3"
          stroke-linecap="round"
        />
        <!-- Magnifying Glass -->
        <g filter="url(#searchGlow)">
          <circle
            cx="115"
            cy="115"
            r="28"
            stroke="url(#searchGrad)"
            stroke-width="4"
            fill="rgba(129, 140, 248, 0.05)"
          />
          <path
            d="M135 135 L160 160"
            stroke="url(#searchGrad)"
            stroke-width="4"
            stroke-linecap="round"
          />
        </g>
        <!-- Spark -->
        <circle
          cx="115"
          cy="115"
          r="3"
          fill="white"
          opacity="0.8"
        />
      </svg>
    </div>

    <h3 class="empty-title">
      {{ title }}
    </h3>
    <p class="empty-description">
      {{ description }}
    </p>

    <!-- Optional action button or slot -->
    <div class="empty-actions">
      <slot>
        <button
          v-if="actionLabel"
          class="btn btn-primary btn-empty-action"
          @click="$emit('action')"
        >
          {{ actionLabel }}
        </button>
      </slot>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AppEmptyState',
  props: {
    type: {
      type: String,
      default: 'tasks',
      validator: (value) => ['tasks', 'habits', 'notes', 'search'].includes(value)
    },
    title: {
      type: String,
      default: 'Ma’lumotlar vaqtinchalik mavjud emas'
    },
    description: {
      type: String,
      default: 'Hozircha hech qanday ma’lumot qo’shilmagan.'
    },
    actionLabel: {
      type: String,
      default: ''
    },
    compact: {
      type: Boolean,
      default: false
    }
  },
  emits: ['action']
}
</script>

<style scoped>
.empty-state-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 3rem 2rem;
  max-width: 420px;
  margin: 2rem auto;
}

.empty-state-wrapper.compact {
  padding: 1rem 0.5rem;
  max-width: 100%;
  margin: 0.5rem auto;
}

.illustration-container {
  margin-bottom: 1.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  animation: float 4s ease-in-out infinite;
}

.illustration-container svg {
  width: 160px;
  height: 160px;
  transition: width 0.3s ease, height 0.3s ease;
}

.empty-state-wrapper.compact .illustration-container svg {
  width: 90px;
  height: 90px;
}

.empty-state-wrapper.compact .illustration-container {
  margin-bottom: 0.5rem;
}

.empty-state-wrapper.compact .empty-title {
  font-size: 0.95rem;
  margin-bottom: 0.25rem;
}

.empty-state-wrapper.compact .empty-description {
  font-size: 0.825rem;
  margin-bottom: 0.25rem;
}

.empty-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: #f8fafc;
  margin: 0 0 0.5rem 0;
  letter-spacing: -0.02em;
}

.empty-description {
  font-size: 0.925rem;
  color: #94a3b8;
  line-height: 1.5;
  margin: 0 0 1.5rem 0;
}

.empty-actions {
  display: flex;
  justify-content: center;
}

.btn-empty-action {
  padding: 0.6rem 1.4rem;
  font-size: 0.9rem;
  font-weight: 500;
}

/* Animations */
@keyframes float {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-8px);
  }
}

.animate-fade-in {
  animation: fadeInScale 0.4s cubic-bezier(0.16, 1, 0.3, 1) both;
}

@keyframes fadeInScale {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}
</style>
