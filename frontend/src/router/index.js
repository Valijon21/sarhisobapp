import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'

const DashboardView = () => import('../views/DashboardView.vue')
const CalendarView = () => import('../views/CalendarView.vue')
const HabitsView = () => import('../views/HabitsView.vue')
const NotesView = () => import('../views/NotesView.vue')
const AIAssistantView = () => import('../views/AIAssistantView.vue')
const SearchView = () => import('../views/SearchView.vue')
const AnalyticsView = () => import('../views/AnalyticsView.vue')

const SettingsView = () => import('../views/SettingsView.vue')

const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
        {
            path: '/',
            name: 'dashboard',
            component: DashboardView,
            meta: { badge: 'Boshqaruv' }
        },
        {
            path: '/calendar',
            name: 'calendar',
            component: CalendarView,
            meta: { badge: 'Taqvim' }
        },
        {
            path: '/habits',
            name: 'habits',
            component: HabitsView,
            meta: { badge: 'Odatlar' }
        },
        {
            path: '/notes',
            name: 'notes',
            component: NotesView,
            meta: { badge: 'Eslatmalar' }
        },
        {
            path: '/ai-assistant',
            name: 'ai-assistant',
            component: AIAssistantView,
            meta: { badge: 'AI Assistant' }
        },
        {
            path: '/search',
            name: 'search',
            component: SearchView,
            meta: { badge: 'Aqlli Qidiruv' }
        },
        {
            path: '/analytics',
            name: 'analytics',
            component: AnalyticsView,
            meta: { badge: 'Unumdorlik' }
        },
        {
            path: '/settings',
            name: 'settings',
            component: SettingsView,
            meta: { badge: 'Sozlamalar' }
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
        },
        {
            path: '/:pathMatch(.*)*',
            name: 'not-found',
            component: () => import('../views/NotFoundView.vue')
        }
    ]
})

router.beforeEach((to, from, next) => {
    const isAuthenticated = localStorage.getItem('is_authenticated') === 'true'

    if (to.name !== 'login' && to.name !== 'register' && !isAuthenticated) {
        next({ name: 'login' })
    } else if ((to.name === 'login' || to.name === 'register') && isAuthenticated) {
        next({ name: 'dashboard' })
    } else {
        next()
    }
})

export default router
