import axios from "axios";

// Same-origin by default: the Vite dev server proxies /api to Django, and in production Django serves the build.
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";
const TOKEN_KEY = "pcd.tokens";

export const tokenStore = {
  get: () => {
    try { return JSON.parse(localStorage.getItem(TOKEN_KEY)) || null; } catch { return null; }
  },
  set: (tokens) => localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens)),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

const client = axios.create({ baseURL: BASE_URL, timeout: 60000 });

client.interceptors.request.use((config) => {
  const tokens = tokenStore.get();
  if (tokens?.access) config.headers.Authorization = `Bearer ${tokens.access}`;
  return config;
});

let onSessionExpired = () => {};
export const setSessionExpiredHandler = (fn) => { onSessionExpired = fn; };

// On 401 try one silent refresh, then retry the original request. If that fails, the session is over.
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const tokens = tokenStore.get();
    if (error.response?.status === 401 && tokens?.refresh && !original._retried && !original.url.includes("/auth/")) {
      original._retried = true;
      try {
        const { data } = await axios.post(`${BASE_URL}/auth/refresh/`, { refresh: tokens.refresh });
        tokenStore.set({ access: data.access, refresh: data.refresh || tokens.refresh });
        original.headers.Authorization = `Bearer ${data.access}`;
        return client(original);
      } catch {
        tokenStore.clear();
        onSessionExpired();
      }
    }
    return Promise.reject(error);
  }
);

// Turn any API/network error into a short message for the UI.
export function errorMessage(error) {
  const data = error?.response?.data;
  if (!data) return error?.code === "ECONNABORTED" ? "The request timed out." : "Cannot reach the server.";
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const first = Object.entries(data)[0];
  if (first) return `${first[0]}: ${Array.isArray(first[1]) ? first[1].join(" ") : first[1]}`;
  return "Something went wrong.";
}

export default client;
