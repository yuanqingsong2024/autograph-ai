/**
 * 用户与认证 API 模块
 */
import { service } from "../client";
import type { AxiosProgressEvent } from "axios";

interface LoginParams { username: string; password: string }
interface ActivityParams { page?: number; size?: number; type?: string }
interface AvatarUploadParams { file: File; onProgress?: (pct: number) => void }

export const user = {
  login: (params: LoginParams) => service.post("/auth/login", params),
  logout: () => service.post("/auth/logout"),
  getInfo: () => service.get("/auth/user-info"),
  updateInfo: (params: { nickname?: string; email?: string }) =>
    service.put("/auth/user-info", params),
  changePassword: (params: { old_password: string; new_password: string }) =>
    service.post("/auth/change-password", params),
  verifyToken: () => service.get("/auth/verify-token"),

  // 用户资料
  getProfile: () => service.get("/api/user/profile"),
  updateProfile: (params: { nickname?: string; bio?: string; website?: string }) =>
    service.put("/api/user/profile", params),
  getStatistics: () => service.get("/api/user/statistics"),
  getActivities: (params: ActivityParams) =>
    service.get("/api/user/activities", { params }),
  getPreferences: () => service.get("/api/user/preferences"),
  updatePreferences: (params: Record<string, unknown>) =>
    service.put("/api/user/preferences", params),
  uploadAvatar: (file: File, onProgress?: (pct: number) => void) => {
    const formData = new FormData();
    formData.append("avatar", file);
    return service.post("/api/user/avatar", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent: AxiosProgressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(
            Math.round((progressEvent.loaded * 100) / progressEvent.total),
          );
        }
      },
    });
  },
};

export const notification = {
  getList: (params: { page?: number; size?: number; read?: boolean }) =>
    service.get("/notification/list", { params }),
  getDetail: (id: string) =>
    service.get(`/api/notification/${parseInt(id, 10)}`),
  markAsRead: (id: string) =>
    service.put(`/api/notification/${parseInt(id, 10)}/read`),
  markAllAsRead: () => service.put("/api/notification/read-all"),
  clearAll: () => service.delete("/api/notification/clear-all"),
  delete: (id: string) =>
    service.delete(`/api/notification/${parseInt(id, 10)}`),
  create: (data: { title: string; content: string; type?: string; user_id?: string }) =>
    service.post("/api/notification/create", data),
};
