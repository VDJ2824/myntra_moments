import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import Header from './Header';

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      name: 'Admin Editor',
      email: 'admin@example.com',
      role: 'ADMIN',
      preferredSizes: ['M']
    },
    logout: vi.fn()
  })
}));

describe('Header', () => {
  it('toggles the mobile navigation panel and keeps the required main links', () => {
    render(
      <MemoryRouter>
        <Header />
      </MemoryRouter>
    );

    const toggle = screen.getByRole('button', { name: /toggle navigation/i });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');

    fireEvent.click(toggle);

    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('link', { name: 'Moments' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Saved Moments' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Wishlist' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Profile' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Admin' })).toBeInTheDocument();
  });
});
