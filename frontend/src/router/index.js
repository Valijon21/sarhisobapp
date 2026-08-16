import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'
import CalendarView from '../views/CalendarView.vue'
import HabitsView from '../views/HabitsView.vue'
import NotesView from '../views/NotesView.vue'
import AIAssistantView from '../views/AIAssistantView.vue'
import SearchView from '../views/SearchView.vue'
import AnalyticsView from '../views/AnalyticsView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'

const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
        {
            path: '/',
            name: 'dashboard',
            component: DashboardView
        },
        {
            path: '/calendar',
            name: 'calendar',
            component: CalendarView
        },
        {
            path: '/habits',
            name: 'habits',
            component: HabitsView
        },
        {
            path: '/notes',
            name: 'notes',
            component: NotesView
        },
        {
            path: '/ai-assistant',
            name: 'ai-assistant',
            component: AIAssistantView
        },
        {
            path: '/search',
            name: 'search',
            component: SearchView
        },
        {
            path: '/analytics',
            name: 'analytics',
            component: AnalyticsView
        },
        {
            path: '/login',
            name: 'login',
            component: LoginView
        },
        {
            path: '/register',
            name: 'register',
            component: RegisterView
        }
    ]
})

router.beforeEach((to, from, next) => {
    const isAuthenticated = !!(localStorage.getItem('access_token') || localStorage.getItem('access'))

    if (to.name !== 'login' && to.name !== 'register' && !isAuthenticated) {
        next({ name: 'login' })
    } else if ((to.name === 'login' || to.name === 'register') && isAuthenticated) {
        next({ name: 'dashboard' })
    } else {
        next()
    }
})

export default router
