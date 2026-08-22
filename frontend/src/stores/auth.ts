import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { authApi, LoginPayload, RegisterPayload } from "@/api/auth"
import { User } from "@/types"

export const useAuthStore = defineStore("auth", () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(localStorage.getItem("pulseforge_access_token"))
  const isLoading = ref(false)
  const isAuthenticated = computed(() => !!token.value)

  const fetchCurrentUser = async () => {
    if (!token.value) return null
    try {
      isLoading.value = true
      const userData = await authApi.getMe()
      user.value = userData
      return userData
    } catch (err) {
      user.value = null
      token.value = null
      localStorage.removeItem("pulseforge_access_token")
      localStorage.removeItem("pulseforge_refresh_token")
      return null
    } finally {
      isLoading.value = false
    }
  }

  const login = async (payload: LoginPayload) => {
    isLoading.value = true
    try {
      const tokens = await authApi.login(payload)
      token.value = tokens.access_token
      localStorage.setItem("pulseforge_access_token", tokens.access_token)
      localStorage.setItem("pulseforge_refresh_token", tokens.refresh_token)
      await fetchCurrentUser()
    } finally {
      isLoading.value = false
    }
  }

  const register = async (payload: RegisterPayload) => {
    isLoading.value = true
    try {
      const tokens = await authApi.register(payload)
      token.value = tokens.access_token
      localStorage.setItem("pulseforge_access_token", tokens.access_token)
      localStorage.setItem("pulseforge_refresh_token", tokens.refresh_token)
      await fetchCurrentUser()
    } finally {
      isLoading.value = false
    }
  }

  const logout = async () => {
    try {
      await authApi.logout()
    } finally {
      user.value = null
      token.value = null
      localStorage.removeItem("pulseforge_access_token")
      localStorage.removeItem("pulseforge_refresh_token")
    }
  }

  return {
    user,
    token,
    isLoading,
    isAuthenticated,
    fetchCurrentUser,
    login,
    register,
    logout,
  }
})
