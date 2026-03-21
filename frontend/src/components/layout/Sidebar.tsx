import { NavLink } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useUIStore } from '../../stores/uiStore';
import {
  LayoutDashboard,
  Brain,
  Network,
  History,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
} from 'lucide-react';

const navItems = [
  { path: '/dashboard', icon: LayoutDashboard, labelKey: 'nav.dashboard' },
  { path: '/analysis', icon: Brain, labelKey: 'nav.analysis' },
  { path: '/graph', icon: Network, labelKey: 'nav.graph' },
  { path: '/history', icon: History, labelKey: 'nav.history' },
];

export default function Sidebar() {
  const { t } = useTranslation();
  const { sidebarCollapsed, setSidebarCollapsed } = useUIStore();

  return (
    <aside
      className={`glass flex flex-col border-r border-terminal-border transition-all duration-300 ${
        sidebarCollapsed ? 'w-16' : 'w-56'
      }`}
    >
      {/* Logo */}
      <div className="flex h-14 items-center gap-2 border-b border-terminal-border px-4">
        <TrendingUp size={22} className="text-accent-blue shrink-0" />
        {!sidebarCollapsed && (
          <span className="text-sm font-semibold text-slate-200 truncate">
            {t('app.title')}
          </span>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-3">
        {navItems.map(({ path, icon: Icon, labelKey }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 mx-2 mb-1 rounded-lg px-3 py-2.5 text-sm font-medium transition-all ${
                isActive
                  ? 'bg-accent-blue/10 text-accent-blue border border-accent-blue/20'
                  : 'text-slate-400 hover:bg-terminal-hover hover:text-slate-200 border border-transparent'
              }`
            }
          >
            <Icon size={18} className="shrink-0" />
            {!sidebarCollapsed && <span>{t(labelKey)}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Collapse toggle */}
      <button
        onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
        className="flex items-center justify-center border-t border-terminal-border p-3 text-slate-500 hover:text-slate-300 transition-colors"
      >
        {sidebarCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
      </button>
    </aside>
  );
}
