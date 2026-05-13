import { create } from 'zustand';
import { authAPI } from '../services/api';

const useAuthStore = create((set) => ({
  user: null,
  token: localStorage.getItem('docuai_token'),
  isAuthenticated: !!localStorage.getItem('docuai_token'),
  loading: false,

  login: async (email, password) => {
    set({ loading: true });
    try {
      const { data } = await authAPI.login({ email, password });
      localStorage.setItem('docuai_token', data.access_token);
      localStorage.setItem('docuai_refresh', data.refresh_token);
      set({ token: data.access_token, isAuthenticated: true, loading: false });
      return { success: true };
    } catch (err) {
      set({ loading: false });
      return { success: false, error: err.response?.data?.detail || 'Login failed' };
    }
  },

  register: async (name, email, password) => {
    set({ loading: true });
    try {
      const { data } = await authAPI.register({ name, email, password });
      localStorage.setItem('docuai_token', data.access_token);
      localStorage.setItem('docuai_refresh', data.refresh_token);
      set({ token: data.access_token, isAuthenticated: true, loading: false });
      return { success: true };
    } catch (err) {
      set({ loading: false });
      return { success: false, error: err.response?.data?.detail || 'Registration failed' };
    }
  },

  fetchUser: async () => {
    try {
      const { data } = await authAPI.me();
      set({ user: data });
    } catch {
      set({ user: null, isAuthenticated: false, token: null });
      localStorage.removeItem('docuai_token');
    }
  },

  logout: () => {
    localStorage.removeItem('docuai_token');
    localStorage.removeItem('docuai_refresh');
    set({ user: null, token: null, isAuthenticated: false });
  },
}));

export default useAuthStore;
