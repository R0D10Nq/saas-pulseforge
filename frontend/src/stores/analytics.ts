import { defineStore } from "pinia"
import { ref } from "vue"
import { analyticsApi } from "@/api/analytics"
import { AnalyticsOverview } from "@/types"

export const useAnalyticsStore = defineStore("analytics", () => {
  const overview = ref<AnalyticsOverview | null>(null)
  const isLoading = ref(false)

  const fetchOverview = async (
    workspaceId: string,
    params: { days?: number; project_id?: string; endpoint_id?: string } = {}
  ) => {
    isLoading.value = true
    try {
      const data = await analyticsApi.getOverview(workspaceId, params)
      overview.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  return {
    overview,
    isLoading,
    fetchOverview,
  }
})
