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

const email = ref("")
const password = ref("")
const firstName = ref("")
const lastName = ref("")
const workspaceName = ref("Моя компания")
const errorMessage = ref<string | null>(null)
const isLoading = ref(false)

const handleRegister = async () => {
  errorMessage.value = null
  if (password.value.length < 8) {
    errorMessage.value = "Пароль должен содержать минимум 8 символов"
    return
  }

  isLoading.value = true
  try {
    await authStore.register({
      email: email.value,
      password: password.value,
      first_name: firstName.value,
      last_name: lastName.value,
      workspace_name: workspaceName.value,
    })
    notificationStore.success("Регистрация успешно завершена")
    router.push("/dashboard")
  } catch (err: any) {
    const detailMsg = err.response?.data?.error?.message || "Ошибка регистрации"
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
      <h2 class="text-2xl font-bold text-slate-900 tracking-tight">Создание аккаунта</h2>
      <p class="mt-1 text-sm text-slate-500">Начните мониторинг ваших интеграций за 1 минуту</p>
    </div>

    <div class="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
      <div class="bg-white py-8 px-6 shadow-sm rounded-2xl border border-slate-200 sm:px-10">
        <form class="space-y-4" @submit.prevent="handleRegister">
          <ErrorAlert v-if="errorMessage" :message="errorMessage" />

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Название рабочего пространства
            </label>
            <input
              v-model="workspaceName"
              type="text"
              required
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
              placeholder="ООО Технологии"
            />
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                Имя
              </label>
              <input
                v-model="firstName"
                type="text"
                class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
                placeholder="Иван"
              />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                Фамилия
              </label>
              <input
                v-model="lastName"
                type="text"
                class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
                placeholder="Иванов"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Электронная почта
            </label>
            <input
              v-model="email"
              type="email"
              required
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
              placeholder="user@example.com"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
              Пароль (от 8 символов)
            </label>
            <input
              v-model="password"
              type="password"
              required
              minlength="8"
              class="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
              placeholder="••••••••"
            />
          </div>

          <div class="pt-2">
            <Button
              type="submit"
              class="w-full py-2.5"
              :loading="isLoading"
            >
              Зарегистрироваться
            </Button>
          </div>
        </form>

        <div class="mt-6 text-center text-xs text-slate-500 border-t border-slate-100 pt-5">
          Уже есть аккаунт?
          <RouterLink to="/login" class="font-semibold text-blue-600 hover:text-blue-500 ml-1">
            Войти
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>
