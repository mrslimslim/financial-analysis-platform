import { Routes, Route, Navigate } from 'react-router-dom';
import AppShell from './components/layout/AppShell';
import Dashboard from './pages/Dashboard';
import Analysis from './pages/Analysis';
import GraphExplorer from './pages/GraphExplorer';
import History from './pages/History';

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/analysis" element={<Analysis />} />
        <Route path="/graph" element={<GraphExplorer />} />
        <Route path="/history" element={<History />} />
      </Routes>
    </AppShell>
  );
}
