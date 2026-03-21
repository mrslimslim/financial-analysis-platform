import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface UIState {
  language: 'zh' | 'en';
  theme: 'dark' | 'light';
  sidebarOpen: boolean;
  sidebarCollapsed: boolean;

  setLanguage: (lang: 'zh' | 'en') => void;
  toggleLanguage: () => void;
  setTheme: (theme: 'dark' | 'light') => void;
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
}

export const useUIStore = create<UIState>()(
  persist(
    (set) => ({
      language: 'zh',
      theme: 'dark',
      sidebarOpen: true,
      sidebarCollapsed: false,

      setLanguage: (language) => set({ language }),
      toggleLanguage: () => set((s) => ({ language: s.language === 'zh' ? 'en' : 'zh' })),
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
      setSidebarCollapsed: (sidebarCollapsed) => set({ sidebarCollapsed }),
    }),
    {
      name: 'ui-preferences',
    },
  ),
);
