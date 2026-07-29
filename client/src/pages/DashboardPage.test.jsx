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
      ctaLabel: 'Browse Moments',
      image: {
        url: 'https://example.com/slide.jpg'
      }
    },
    {
      id: 'slide-2',
      title: 'Slide Two',
      subtitle: 'Another subtitle',
      ctaHref: '/moments',
      ctaLabel: 'Browse Moments',
      image: {
        url: 'https://example.com/slide-2.jpg'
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
  it('shows consistent homepage hero actions', async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    expect(await screen.findByRole('link', { name: /start a moment/i })).toHaveAttribute(
      'href',
      '/moments/builder'
    );
    expect(screen.getAllByRole('link', { name: /browse moments/i }).length).toBeGreaterThanOrEqual(1);
  });

  it('does not render a duplicate start button when the secondary CTA is missing', async () => {
    getHomepage.mockResolvedValue({
      data: {
        ...homepage,
        carousel: [
          {
            ...homepage.carousel[0],
            ctaHref: '',
            ctaLabel: ''
          }
        ],
        featuredSavedMoment: {
          ...homepage.featuredSavedMoment
        }
      }
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    const startLinks = await screen.findAllByRole('link', { name: /start a moment/i });
    expect(startLinks).toHaveLength(1);
    expect(startLinks[0]).toHaveAttribute('href', '/moments/builder');
  });

  it('uses the current profile gender cover in the homepage occasion section', async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    const images = await screen.findAllByRole('img', { name: /vacation/i });
    expect(images[0]).toHaveAttribute('src', 'https://example.com/vacation-men-card.jpg');
  });
});
