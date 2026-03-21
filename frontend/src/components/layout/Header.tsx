import { useTranslation } from 'react-i18next';
import { useUIStore } from '../../stores/uiStore';
import { Globe, Moon, Sun, Menu } from 'lucide-react';

export default function Header() {
  const { t, i18n } = useTranslation();
  const { language, theme, toggleLanguage, setTheme, toggleSidebar } = useUIStore();

  const handleLanguageToggle = () => {
    const next = language === 'zh' ? 'en' : 'zh';
    toggleLanguage();
    i18n.changeLanguage(next);
  };

  return (
    <header className="glass flex h-14 items-center justify-between border-b border-terminal-border px-4">
      <div className="flex items-center gap-3">
        <button
          onClick={toggleSidebar}
          className="rounded-lg p-2 text-slate-400 hover:bg-terminal-hover hover:text-slate-200 lg:hidden"
        >
          <Menu size={20} />
        </button>
        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-accent-green animate-pulse-glow" />
          <span className="text-xs font-medium text-slate-500 font-mono">LIVE</span>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={handleLanguageToggle}
          className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium text-slate-400 hover:bg-terminal-hover hover:text-slate-200 transition-colors"
        >
          <Globe size={14} />
          <span>{language === 'zh' ? '中' : 'EN'}</span>
        </button>
        <button
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          className="rounded-lg p-2 text-slate-400 hover:bg-terminal-hover hover:text-slate-200 transition-colors"
        >
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </button>
      </div>
    </header>
  );
}
