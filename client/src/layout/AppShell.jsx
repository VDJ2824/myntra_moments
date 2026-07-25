import { Outlet } from 'react-router-dom';
import Header from '../components/Header';

export default function AppShell() {
  return (
    <div className="app-frame">
      <Header />
      <main className="page-shell">
        <Outlet />
      </main>
    </div>
  );
}
