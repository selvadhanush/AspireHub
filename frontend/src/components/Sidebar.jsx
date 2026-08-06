import { NavLink } from 'react-router-dom';
import { BookOpen, Cpu, Terminal, User, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const MODULES = [
  { to: '/', label: 'Learning', tag: 'Q', icon: BookOpen, end: true },
  { to: '/copilot', label: 'System Copilot', tag: 'C', icon: Cpu },
  { to: '/interview', label: 'Mock Interview', tag: 'I', icon: Terminal },
];

// Desktop: a permanent rail. Below the 960px breakpoint (see layout.css):
// hidden off-canvas until `isOpen`, then slides in as an overlay drawer.
export default function Sidebar({ isOpen, onNavigate }) {
  const { user, logout } = useAuth();

  return (
    <aside className={`sidebar${isOpen ? ' sidebar--open' : ''}`}>
      <div className="sidebar__brand">
        <span className="sidebar__mark">AH</span>
        <span className="sidebar__name">AspireHub</span>
      </div>

      <nav className="sidebar__nav">
        {MODULES.map(({ to, label, tag, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onNavigate}
            className={({ isActive }) => `sidebar__pin${isActive ? ' sidebar__pin--active' : ''}`}
          >
            <span className="sidebar__pin-tag">{tag}</span>
            <Icon size={18} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar__footer">
        {user && (
          <div className="sidebar__user">
            <User size={16} />
            <span className="sidebar__user-email">{user.email}</span>
          </div>
        )}
        <button onClick={logout} className="sidebar__logout" type="button">
          <LogOut size={16} />
          <span>Log out</span>
        </button>
      </div>
    </aside>
  );
}
