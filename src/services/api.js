import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "https://smart-route-tracker-api.onrender.com/api",
  timeout: 30000,
});

export const fetchHealth = () => api.get("/health").then((r) => r.data);
export const searchLocations = (q) => api.get("/geocode", { params: { q } }).then((r) => r.data);
export const fetchLandmarks = () => api.get("/landmarks").then((r) => r.data);
export const calculateRoute = (payload) => api.post("/route", payload).then((r) => r.data);
export const calculateEmergencyRoute = (payload) => api.post("/emergency/route", payload).then((r) => r.data);
export const fetchHourlyTraffic = (dayOfWeek = 1, weather = "clear") =>
  api.get("/traffic/hourly-forecast", { params: { day_of_week: dayOfWeek, weather } }).then((r) => r.data);
export const fetchHistory = (limit = 10) => api.get("/history", { params: { limit } }).then((r) => r.data);
export const fetchAnalytics = () => api.get("/analytics/summary").then((r) => r.data);

export default api;
