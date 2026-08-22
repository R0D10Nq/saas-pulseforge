import { defineStore } from "pinia"
import { ref } from "vue"
import { auditApi } from "@/api/audit"
import { AuditLog } from "@/types"

export const useAuditStore = defineStore("audit", () => {
  const logs = ref<AuditLog[]>([])
  const isLoading = ref(false)

  const fetchLogs = async (workspaceId: string, limit = 50, offset = 0) => {
    isLoading.value = true
    try {
      const data = await auditApi.list(workspaceId, limit, offset)
      logs.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  return {
    logs,
    isLoading,
    fetchLogs,
  }
})
