import { createRouter, createWebHistory, RouteRecordRaw } from "vue-router"
import { useAuthStore } from "@/stores/auth"

import AppLayout from "@/components/layout/AppLayout.vue"
import LoginView from "@/views/LoginView.vue"
import RegisterView from "@/views/RegisterView.vue"
import DashboardView from "@/views/DashboardView.vue"
import EventsView from "@/views/EventsView.vue"
import EventDetailView from "@/views/EventDetailView.vue"
import ProjectsView from "@/views/ProjectsView.vue"
import ProjectDetailView from "@/views/ProjectDetailView.vue"
import EndpointsView from "@/views/EndpointsView.vue"
import EndpointDetailView from "@/views/EndpointDetailView.vue"
import AuditLogView from "@/views/AuditLogView.vue"
import SettingsWorkspaceView from "@/views/SettingsWorkspaceView.vue"
import SettingsMembersView from "@/views/SettingsMembersView.vue"
import SettingsProfileView from "@/views/SettingsProfileView.vue"

const routes: RouteRecordRaw[] = [
  {
    path: "/login",
    name: "Login",
    component: LoginView,
    meta: { guestOnly: true, title: "Вход в систему" },
  },
  {
    path: "/register",
    name: "Register",
    component: RegisterView,
    meta: { guestOnly: true, title: "Регистрация" },
  },
  {
    path: "/",
    component: AppLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: "",
        redirect: "/dashboard",
      },
      {
        path: "dashboard",
        name: "Dashboard",
        component: DashboardView,
        meta: { title: "Дашборд мониторинга" },
      },
      {
        path: "events",
        name: "Events",
        component: EventsView,
        meta: { title: "Журнал событий" },
      },
      {
        path: "events/:id",
        name: "EventDetail",
        component: EventDetailView,
        meta: { title: "Детали события" },
      },
      {
        path: "projects",
        name: "Projects",
        component: ProjectsView,
        meta: { title: "Проекты" },
      },
      {
        path: "projects/:id",
        name: "ProjectDetail",
        component: ProjectDetailView,
        meta: { title: "Детали проекта" },
      },
      {
        path: "endpoints",
        name: "Endpoints",
        component: EndpointsView,
        meta: { title: "Вебхук-эндпоинты" },
      },
      {
        path: "endpoints/:id",
        name: "EndpointDetail",
        component: EndpointDetailView,
        meta: { title: "Настройка эндпоинта" },
      },
      {
        path: "audit-log",
        name: "AuditLog",
        component: AuditLogView,
        meta: { title: "Журнал аудита" },
      },
      {
        path: "settings/workspace",
        name: "SettingsWorkspace",
        component: SettingsWorkspaceView,
        meta: { title: "Настройки пространства" },
      },
      {
        path: "settings/members",
        name: "SettingsMembers",
        component: SettingsMembersView,
        meta: { title: "Участники пространства" },
      },
      {
        path: "settings/profile",
        name: "SettingsProfile",
        component: SettingsProfileView,
        meta: { title: "Профиль пользователя" },
      },
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    redirect: "/dashboard",
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to, _from, next) => {
  const authStore = useAuthStore()

  // Fetch current user if token exists but user not loaded
  if (authStore.isAuthenticated && !authStore.user) {
    await authStore.fetchCurrentUser()
  }

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return next({ name: "Login" })
  }

  if (to.meta.guestOnly && authStore.isAuthenticated) {
    return next({ name: "Dashboard" })
  }

  document.title = `${to.meta.title ? `${to.meta.title} — ` : ""}PulseForge`
  next()
})
