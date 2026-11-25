
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'calendario',
    component: () => import('../views/CalendarioView.vue')
  },
  {
    path: '/eventos',
    name: 'eventos',
    component: () => import('../views/EventosView.vue')
  },
  {
    path: '/salones',
    name: 'salones',
    component: () => import('../views/SalonesView.vue')
  },
  {
    path: '/reservaciones',
    name: 'reservaciones',
    component: () => import('../views/ReservacionesView.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
