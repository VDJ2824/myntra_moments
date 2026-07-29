import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import MomentsPage from './MomentsPage';

const authState = {
  user: {
    gender: 'Female'
  }
};

const getOccasions = vi.fn();

vi.mock('../context/AuthContext', () => ({
  useAuth: () => authState
}));

vi.mock('../api/client', () => ({
  apiClient: {
    getOccasions: (...args) => getOccasions(...args)
  }
}));

const occasions = [
  {
    id: 'occasion-wedding',
    name: 'Wedding',
    slug: 'wedding',
    description: 'Elevated celebratory styling.',
    gradientStart: '#8E2DE2',
    gradientEnd: '#E94057',
    accentColour: '#FFD1DC',
    heroImage: {
      url: 'https://example.com/default-wedding.jpg',
      optimizedUrls: {
        card: 'https://example.com/default-wedding-card.jpg'
      }
    },
    heroImages: {
      Women: {
        url: 'https://example.com/wedding-women.jpg',
        optimizedUrls: {
          card: 'https://example.com/wedding-women-card.jpg'
        }
      },
      Men: {
        url: 'https://example.com/wedding-men.jpg',
        optimizedUrls: {
          card: 'https://example.com/wedding-men-card.jpg'
        }
      }
    }
  }
];

beforeEach(() => {
  getOccasions.mockReset();
  authState.user.gender = 'Female';
  getOccasions.mockResolvedValue({ data: { occasions } });
});

afterEach(() => {
  cleanup();
});

describe('MomentsPage', () => {
  it('uses the women cover when the profile gender is female', async () => {
    render(
      <MemoryRouter>
        <MomentsPage />
      </MemoryRouter>
    );

    const image = await screen.findByRole('img', { name: /wedding/i });
    expect(image).toHaveAttribute('src', 'https://example.com/wedding-women-card.jpg');
  });

  it('uses the men cover when the profile gender changes', async () => {
    authState.user.gender = 'Men';
    render(
      <MemoryRouter>
        <MomentsPage />
      </MemoryRouter>
    );

    const image = await screen.findByRole('img', { name: /wedding/i });
    expect(image).toHaveAttribute('src', 'https://example.com/wedding-men-card.jpg');
  });
});
