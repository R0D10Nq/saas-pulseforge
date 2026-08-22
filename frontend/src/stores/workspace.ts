import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { workspacesApi } from "@/api/workspaces"
import { Workspace, WorkspaceMember, WorkspaceRole } from "@/types"

export const useWorkspaceStore = defineStore("workspace", () => {
  const workspaces = ref<Workspace[]>([])
  const currentWorkspace = ref<Workspace | null>(null)
  const members = ref<WorkspaceMember[]>([])
  const isLoading = ref(false)

  const currentRole = computed<WorkspaceRole>(() => {
    return currentWorkspace.value?.role || "VIEWER"
  })

  const isOwner = computed(() => currentRole.value === "OWNER")
  const isAdmin = computed(() => ["OWNER", "ADMIN"].includes(currentRole.value))
  const canEdit = computed(() => ["OWNER", "ADMIN", "MEMBER"].includes(currentRole.value))

  const fetchWorkspaces = async () => {
    isLoading.value = true
    try {
      const data = await workspacesApi.list()
      workspaces.value = data
      const savedId = localStorage.getItem("pulseforge_active_workspace_id")
      const found = data.find((w) => w.id === savedId)
      if (found) {
        currentWorkspace.value = found
      } else if (data.length > 0) {
        currentWorkspace.value = data[0]
        localStorage.setItem("pulseforge_active_workspace_id", data[0].id)
      }
    } finally {
      isLoading.value = false
    }
  }

  const setCurrentWorkspace = (workspace: Workspace) => {
    currentWorkspace.value = workspace
    localStorage.setItem("pulseforge_active_workspace_id", workspace.id)
  }

  const createWorkspace = async (name: string, slug?: string) => {
    const ws = await workspacesApi.create({ name, slug })
    await fetchWorkspaces()
    setCurrentWorkspace(ws)
    return ws
  }

  const updateWorkspace = async (name?: string, retention_days?: number) => {
    if (!currentWorkspace.value) return
    const updated = await workspacesApi.update(currentWorkspace.value.id, { name, retention_days })
    currentWorkspace.value = updated
    await fetchWorkspaces()
    return updated
  }

  const deleteWorkspace = async () => {
    if (!currentWorkspace.value) return
    await workspacesApi.delete(currentWorkspace.value.id)
    await fetchWorkspaces()
  }

  const fetchMembers = async () => {
    if (!currentWorkspace.value) return
    isLoading.value = true
    try {
      const data = await workspacesApi.listMembers(currentWorkspace.value.id)
      members.value = data
    } finally {
      isLoading.value = false
    }
  }

  const addMember = async (email: string, role: WorkspaceRole) => {
    if (!currentWorkspace.value) return
    const newMember = await workspacesApi.addMember(currentWorkspace.value.id, { email, role })
    await fetchMembers()
    return newMember
  }

  const updateMemberRole = async (userId: string, role: WorkspaceRole) => {
    if (!currentWorkspace.value) return
    const updated = await workspacesApi.updateMemberRole(currentWorkspace.value.id, userId, role)
    await fetchMembers()
    return updated
  }

  const removeMember = async (userId: string) => {
    if (!currentWorkspace.value) return
    await workspacesApi.removeMember(currentWorkspace.value.id, userId)
    await fetchMembers()
  }

  return {
    workspaces,
    currentWorkspace,
    members,
    isLoading,
    currentRole,
    isOwner,
    isAdmin,
    canEdit,
    fetchWorkspaces,
    setCurrentWorkspace,
    createWorkspace,
    updateWorkspace,
    deleteWorkspace,
    fetchMembers,
    addMember,
    updateMemberRole,
    removeMember,
  }
})
