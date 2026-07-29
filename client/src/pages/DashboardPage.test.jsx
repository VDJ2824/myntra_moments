import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import DashboardPage from './DashboardPage';

const authState = {
  user: {
    gender: 'Male'
  }
};

const getHomepage = vi.fn();

vi.mock('../context/AuthContext', () => ({
  useAuth: () => authState
}));

vi.mock('../api/client', () => ({
  apiClient: {
    getHomepage: (...args) => getHomepage(...args)
  }
}));

const homepage = {
  carousel: [
    {
      id: 'slide-1',
      title: 'Slide',
      subtitle: 'Subtitle',
      ctaHref: '/moments',
      ctaLabel: 'View',
      image: {
        url: 'https://example.com/slide.jpg'
      }
    }
  ],
  featuredProducts: [],
  featuredSavedMoment: {
    name: 'Weekend Edit',
    occasion: 'Vacation',
    budget: 4800,
    requiredDate: '2026-08-02'
  },
  occasions: [
    {
      id: 'occasion-vacation',
      name: 'Vacation',
      slug: 'vacation',
      description: 'Relaxed pieces for bright getaways.',
      gradientStart: '#FFB347',
      gradientEnd: '#FF6F61',
      accentColour: '#FFF0D9',
      heroImage: {
        url: 'https://example.com/default-vacation.jpg',
        optimizedUrls: {
          card: 'https://example.com/default-vacation-card.jpg'
        }
      },
      heroImages: {
        Women: {
          url: 'https://example.com/vacation-women.jpg',
          optimizedUrls: {
            card: 'https://example.com/vacation-women-card.jpg'
          }
        },
        Men: {
          url: 'https://example.com/vacation-men.jpg',
          optimizedUrls: {
            card: 'https://example.com/vacation-men-card.jpg'
          }
        }
      }
    }
  ]
};

beforeEach(() => {
  getHomepage.mockReset();
  authState.user.gender = 'Male';
  getHomepage.mockResolvedValue({ data: homepage });
});

describe('DashboardPage', () => {
  it('uses the current profile gender cover in the homepage occasion section', async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    const image = await screen.findByRole('img', { name: /vacation/i });
    expect(image).toHaveAttribute('src', 'https://example.com/vacation-men-card.jpg');
  });
});
