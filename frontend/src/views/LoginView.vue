<script setup lang="ts">
import { ref } from "vue"
import { useRouter } from "vue-router"
import { useAuthStore } from "@/stores/auth"
import { useNotificationStore } from "@/stores/notification"
import Button from "@/components/common/Button.vue"
import ErrorAlert from "@/components/common/ErrorAlert.vue"

const router = useRouter()
const authStore = useAuthStore()
const notificationStore = useNotificationStore()

const email = ref("demo@example.com")
const password = ref("DemoPassword123!")
const errorMessage = ref<string | null>(null)
const isLoading = ref(false)

const handleLogin = async () => {
  errorMessage.value = null
  isLoading.value = true
  try {
    await authStore.login({ email: email.value, password: password.value })
    notificationStore.success("Успешный вход в систему")
    router.push("/dashboard")
  } catch (err: any) {
    const detailMsg = err.response?.data?.error?.message || "Ошибка входа в систему"
    errorMessage.value = detailMsg
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-slate-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
    <div class="sm:mx-auto sm:w-full sm:max-w-md text-center">
      <div class="w-12 h-12 rounded-xl bg-blue-600 flex items-center justify-center text-white mx-auto shadow-md mb-4">
        <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
      </div>
      <h2 class="text-2xl font-bold text-slate-900 tracking-tight">PulseForge</h2>
      <p class="mt-1 text-sm text-slate-500">Войдите в свою учетную запись</p>
    </div>

    <div class="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
      <div class="bg-white py-8 px-6 shadow-sm rounded-2xl border border-slate-200 sm:px-10">
        <form class="space-y-5" @submit.prevent="handleLogin">
          <ErrorAlert v-if="errorMessage" :message="errorMessage" />

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Электронная почта
            </label>
            <input
              v-model="email"
              type="email"
              required
              class="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
              placeholder="user@example.com"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Пароль
            </label>
            <input
              v-model="password"
              type="password"
              required
              class="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
              placeholder="••••••••"
            />
          </div>

          <div>
            <Button
              type="submit"
              class="w-full py-2.5"
              :loading="isLoading"
            >
              Войти в систему
            </Button>
          </div>
        </form>

        <div class="mt-6 text-center text-xs text-slate-500 border-t border-slate-100 pt-5">
          Нет учетной записи?
          <RouterLink to="/register" class="font-semibold text-blue-600 hover:text-blue-500 ml-1">
            Зарегистрироваться
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>
