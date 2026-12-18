import { create } from "zustand";
import { persist } from "zustand/middleware";
import axios from "axios";

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

type User = { id: number; email: string; role: string; allowed_pages: string[]; can_view_financial: boolean };

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  login: (email: string, password: string, totp?: string) => Promise<void>;
  refresh: () => Promise<boolean>;
  loadMe: () => Promise<void>;
  logout: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      login: async (email, password, totp) => {
        const { data } = await axios.post(`${BASE}/auth/login`, { email, password, totp_code: totp });
        set({ accessToken: data.access_token, refreshToken: data.refresh_token });
        await get().loadMe();
      },
      refresh: async () => {
        try {
          const { data } = await axios.post(`${BASE}/auth/refresh`, { refresh_token: get().refreshToken });
          set({ accessToken: data.access_token, refreshToken: data.refresh_token });
          return true;
        } catch { return false; }
      },
      loadMe: async () => {
        const { data } = await axios.get(`${BASE}/auth/me`, { headers: { Authorization: `Bearer ${get().accessToken}` } });
        set({ user: data });
      },
      logout: () => set({ accessToken: null, refreshToken: null, user: null }),
    }),
    { name: "dde-auth" }
  )
);