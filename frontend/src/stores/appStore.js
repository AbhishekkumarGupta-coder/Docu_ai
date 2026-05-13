import { create } from 'zustand';
import { documentsAPI, mediaAPI, chatAPI } from '../services/api';

const useAppStore = create((set, get) => ({
  // Documents
  documents: [],
  documentsLoading: false,
  fetchDocuments: async () => {
    set({ documentsLoading: true });
    try {
      const { data } = await documentsAPI.list();
      set({ documents: data, documentsLoading: false });
    } catch {
      set({ documentsLoading: false });
    }
  },

  // Media
  mediaFiles: [],
  mediaLoading: false,
  fetchMedia: async () => {
    set({ mediaLoading: true });
    try {
      const { data } = await mediaAPI.list();
      set({ mediaFiles: data, mediaLoading: false });
    } catch {
      set({ mediaLoading: false });
    }
  },

  // Chat
  sessions: [],
  currentSession: null,
  messages: [],
  chatLoading: false,

  fetchSessions: async () => {
    try {
      const { data } = await chatAPI.listSessions();
      set({ sessions: data });
    } catch { /* ignore */ }
  },

  setCurrentSession: (session) => set({ currentSession: session }),

  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  clearMessages: () => set({ messages: [] }),

  // Selected items for chat context
  selectedDocIds: [],
  selectedMediaIds: [],
  toggleDocSelection: (id) =>
    set((s) => ({
      selectedDocIds: s.selectedDocIds.includes(id)
        ? s.selectedDocIds.filter((d) => d !== id)
        : [...s.selectedDocIds, id],
    })),
  toggleMediaSelection: (id) =>
    set((s) => ({
      selectedMediaIds: s.selectedMediaIds.includes(id)
        ? s.selectedMediaIds.filter((m) => m !== id)
        : [...s.selectedMediaIds, id],
    })),
}));

export default useAppStore;
