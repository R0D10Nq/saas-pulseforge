import { defineStore } from "pinia"
import { ref } from "vue"

export type ToastType = "success" | "error" | "info" | "warning"

export interface ToastItem {
  id: string
  message: string
  type: ToastType
  duration?: number
}

export const useNotificationStore = defineStore("notification", () => {
  const toasts = ref<ToastItem[]>([])

  const addToast = (message: string, type: ToastType = "info", duration = 4000) => {
    const id = Math.random().toString(36).substring(2, 9)
    toasts.value.push({ id, message, type, duration })

    if (duration > 0) {
      setTimeout(() => {
        removeToast(id)
      }, duration)
    }
  }

  const removeToast = (id: string) => {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  const success = (msg: string) => addToast(msg, "success")
  const error = (msg: string) => addToast(msg, "error", 5000)
  const info = (msg: string) => addToast(msg, "info")
  const warning = (msg: string) => addToast(msg, "warning")

  return {
    toasts,
    addToast,
    removeToast,
    success,
    error,
    info,
    warning,
  }
})
