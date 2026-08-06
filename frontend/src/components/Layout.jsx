import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import TitleBlock from './TitleBlock';
import { TitleBlockProvider } from './TitleBlockContext';

export default function Layout() {
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <TitleBlockProvider>
      <div className="app-shell">
        <Sidebar isOpen={drawerOpen} onNavigate={() => setDrawerOpen(false)} />
        {drawerOpen && <div className="sidebar-backdrop" onClick={() => setDrawerOpen(false)} />}
        <div className="main-pane">
          <TitleBlock onMenuClick={() => setDrawerOpen((v) => !v)} />
          <div className="canvas">
            <Outlet />
          </div>
        </div>
      </div>
    </TitleBlockProvider>
  );
}
