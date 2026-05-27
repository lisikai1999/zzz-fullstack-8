import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: () => import('../views/DashboardView.vue'),
    },
    {
      path: '/strategies',
      name: 'strategies',
      component: () => import('../views/StrategyView.vue'),
    },
    {
      path: '/strategies/:id',
      name: 'strategy-detail',
      component: () => import('../views/StrategyDetailView.vue'),
    },
    {
      path: '/backtest',
      name: 'backtest-list',
      component: () => import('../views/BacktestListView.vue'),
    },
    {
      path: '/backtest/:id',
      name: 'backtest-detail',
      component: () => import('../views/BacktestDetailView.vue'),
    },
    {
      path: '/walk-forward/:id',
      name: 'walk-forward-detail',
      component: () => import('../views/WalkForwardView.vue'),
    },
    {
      path: '/data',
      name: 'data',
      component: () => import('../views/DataView.vue'),
    },
  ],
})

export default router
