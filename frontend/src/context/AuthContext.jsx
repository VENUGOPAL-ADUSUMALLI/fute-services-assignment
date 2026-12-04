import { createContext, useCallback, useEffect, useMemo, useState } from "react";
import { authApi } from "../api/endpoints.js";
import { setSessionExpiredHandler, tokenStore } from "../api/client.js";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionMessage, setSessionMessage] = useState("");

  const logout = useCallback(async (message = "") => {
    const tokens = tokenStore.get();
    tokenStore.clear();
    setUser(null);
    setSessionMessage(message);
    if (tokens?.refresh) {
      try { await authApi.logout(tokens.refresh); } catch { /* token already invalid - nothing to do */ }
    }
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => logout("Your session has expired. Please log in again."));
    if (!tokenStore.get()) { setLoading(false); return; }
    authApi.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false));
  }, [logout]);

  const login = useCallback(async (email, password) => {
    const data = await authApi.login(email, password);
    tokenStore.set({ access: data.access, refresh: data.refresh });
    setUser(data.user);
    setSessionMessage("");
    return data.user;
  }, []);

  const value = useMemo(() => ({ user, loading, login, logout, sessionMessage }), [user, loading, login, logout, sessionMessage]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
