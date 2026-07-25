import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const navItems = [
  { to: '/moments', label: 'Moments' },
  { to: '/saved-moments', label: 'Saved Moments' },
  { to: '/wishlist', label: 'Wishlist' },
  { to: '/profile', label: 'Profile' }
];

export default function Header() {
  const { user, logout } = useAuth();
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  function closeMenu() {
    setIsMobileOpen(false);
  }

  return (
    <header className="site-header">
      <NavLink to="/" className="brand-lockup" onClick={closeMenu}>
        <span className="brand-badge" aria-hidden="true">
          MM
        </span>
        <div>
          <p className="eyebrow">Curated Occasion Styling</p>
          <h1 className="brand">Myntra Moments</h1>
        </div>
      </NavLink>

      <button
        type="button"
        className="nav-toggle"
        aria-expanded={isMobileOpen}
        aria-controls="primary-navigation"
        aria-label="Toggle navigation"
        onClick={() => setIsMobileOpen((current) => !current)}
      >
        <span />
        <span />
        <span />
      </button>

      <div className={`header-panel${isMobileOpen ? ' open' : ''}`}>
        <nav id="primary-navigation" className="site-nav" aria-label="Primary">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={closeMenu}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="header-actions">
          <div className="user-pill" aria-label="Authentication state">
            <strong>{user?.name}</strong>
            <span>{user?.role === 'ADMIN' ? 'Admin account' : user?.email}</span>
          </div>
          {user?.role === 'ADMIN' ? (
            <NavLink to="/admin" className="ghost-button compact-button" onClick={closeMenu}>
              Admin
            </NavLink>
          ) : null}
          <button type="button" className="ghost-button compact-button" onClick={logout}>
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}
