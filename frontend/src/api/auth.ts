import { apiClient } from "./client"
import { User } from "@/types"

export interface RegisterPayload {
  email: string
  password: string
  first_name?: string
  last_name?: string
  workspace_name: string
}

export interface LoginPayload {
  email: string
  password: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export const authApi = {
  async register(payload: RegisterPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/register", payload)
    return data
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload)
    return data
  },

  async logout(): Promise<void> {
    try {
      await apiClient.post("/auth/logout")
    } finally {
      localStorage.removeItem("pulseforge_access_token")
      localStorage.removeItem("pulseforge_refresh_token")
    }
  },

  async getMe(): Promise<User> {
    const { data } = await apiClient.get<User>("/auth/me")
    return data
  },
}
