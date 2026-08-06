import { useLocation } from 'react-router-dom';
import { Menu, BookOpen, Cpu, Terminal } from 'lucide-react';
import { useSessionTitle } from '../hooks/useSessionTitle';

// Drafting-sheet title block: module identity + a running "sheet number" +
// the current session's title -- the redesign's signature element (see
// CLAUDE.md's frontend redesign plan).
const MODULES = {
  '/': { label: 'Learning', sheet: '01', icon: BookOpen },
  '/copilot': { label: 'System Copilot', sheet: '02', icon: Cpu },
  '/interview': { label: 'Mock Interview', sheet: '03', icon: Terminal },
};

export default function TitleBlock({ onMenuClick }) {
  const location = useLocation();
  const { sessionTitle } = useSessionTitle();
  const mod = MODULES[location.pathname] || MODULES['/'];
  const Icon = mod.icon;

  return (
    <header className="title-block">
      <button className="title-block__menu" onClick={onMenuClick} type="button" aria-label="Open navigation">
        <Menu size={20} />
      </button>
      <div className="title-block__id">
        <Icon size={16} />
        <span>{mod.label}</span>
        <span className="title-block__divider">·</span>
        <span>SHEET {mod.sheet}</span>
      </div>
      <div className="title-block__title">{sessionTitle || 'Untitled session'}</div>
    </header>
  );
}
