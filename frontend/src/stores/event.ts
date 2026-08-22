import { defineStore } from "pinia"
import { ref } from "vue"
import { eventsApi, EventFilterQuery } from "@/api/events"
import { EventDetail, EventItem } from "@/types"

export const useEventStore = defineStore("event", () => {
  const events = ref<EventItem[]>([])
  const currentEvent = ref<EventDetail | null>(null)
  const pagination = ref({
    total: 0,
    page: 1,
    page_size: 25,
    total_pages: 1,
  })
  const isLoading = ref(false)
  const isReplaying = ref(false)

  const fetchEvents = async (workspaceId: string, params: EventFilterQuery = {}) => {
    isLoading.value = true
    try {
      const data = await eventsApi.list(workspaceId, params)
      events.value = data.items
      pagination.value = {
        total: data.total,
        page: data.page,
        page_size: data.page_size,
        total_pages: data.total_pages,
      }
      return data
    } finally {
      isLoading.value = false
    }
  }

  const fetchEvent = async (workspaceId: string, eventId: string) => {
    isLoading.value = true
    try {
      const data = await eventsApi.get(workspaceId, eventId)
      currentEvent.value = data
      return data
    } finally {
      isLoading.value = false
    }
  }

  const replayEvent = async (workspaceId: string, eventId: string) => {
    isReplaying.value = true
    try {
      const delivery = await eventsApi.replay(workspaceId, eventId)
      await fetchEvent(workspaceId, eventId)
      return delivery
    } finally {
      isReplaying.value = false
    }
  }

  return {
    events,
    currentEvent,
    pagination,
    isLoading,
    isReplaying,
    fetchEvents,
    fetchEvent,
    replayEvent,
  }
})
