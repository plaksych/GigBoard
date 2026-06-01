import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../layout/AppLayout.vue'
import LoginPage from '../views/LoginPage.vue'
import DashboardPage from '../views/DashboardPage.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: LoginPage,
    meta: { guestOnly: true }
  },
  {
    path: '/',
    component: AppLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: DashboardPage
      },
      {
        path: 'events',
        name: 'Events',
        component: () => import('../views/EventsPage.vue'),
        meta: { roles: ['organizer', 'manager'] }
      },
      {
        path: 'artists',
        name: 'Artists',
        component: () => import('../views/ArtistsPage.vue'),
        meta: { roles: ['organizer', 'manager'] }
      },
      {
        path: 'bookings',
        name: 'Bookings',
        component: () => import('../views/BookingsPage.vue'),
        meta: { roles: ['organizer', 'manager', 'tech_director'] }
      },
      {
        path: 'tickets',
        name: 'Tickets',
        component: () => import('../views/TicketsPage.vue'),
        meta: { roles: ['organizer', 'cashier'] }
      },
      {
        path: 'equipment',
        name: 'Equipment',
        component: () => import('../views/EquipmentPage.vue'),
        meta: { roles: ['organizer', 'tech_director'] }
      },
      {
        path: 'staff',
        name: 'Staff',
        component: () => import('../views/StaffPage.vue'),
        meta: { roles: ['organizer', 'tech_director'] }
      },
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('../views/ReportsPage.vue'),
        meta: { roles: ['organizer'] }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Навигационный гард для авторизации и ролей
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  const role = localStorage.getItem('user_role')

  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.guestOnly && token) {
    next('/')
  } else if (to.meta.roles && !to.meta.roles.includes(role)) {
    // Если у роли нет доступа к этой странице, перенаправляем на главную
    next('/')
  } else {
    next()
  }
})

export default router
