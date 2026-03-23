/**
 * 用户与认证 API 模块
 */
import { service } from "../client";

export const user = {
  login: (params) => service.post("/api/auth/login", params),
  logout: () => service.post("/api/auth/logout"),
  getInfo: () => service.get("/api/auth/user-info"),
  updateInfo: (params) => service.put("/api/auth/user-info", params),
  changePassword: (params) => service.post("/api/auth/change-password", params),
  verifyToken: () => service.get("/api/auth/verify-token"),

  // 用户资料 (对应 user_profile.py)
  getProfile: () => service.get("/api/user/profile"),
  updateProfile: (params) => service.put("/api/user/profile", params),
  getStatistics: () => service.get("/api/user/statistics"),
  getActivities: (params) => service.get("/api/user/activities", { params }),
  getPreferences: () => service.get("/api/user/preferences"),
  updatePreferences: (params) => service.put("/api/user/preferences", params),
  uploadAvatar: (file, onProgress) => {
    const formData = new FormData();
    formData.append("avatar", file);
    return service.post("/api/user/avatar", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total,
          );
          onProgress(progress);
        }
      },
    });
  },
};

export const notification = {
  getList: (params) => service.get("/api/notification/list", { params }),
  getDetail: (id) => service.get(`/api/notification/${parseInt(id)}`),
  markAsRead: (id) => service.put(`/api/notification/${parseInt(id)}/read`),
  markAllAsRead: () => service.put("/api/notification/read-all"),
  clearAll: () => service.delete("/api/notification/clear-all"),
  delete: (id) => service.delete(`/api/notification/${parseInt(id)}`),
  create: (data) => service.post("/api/notification/create", data),
};
