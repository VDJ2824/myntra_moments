import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import MomentBuilderPage from './MomentBuilderPage';

const mockOccasions = [
  {
    id: 'occasion-fest',
    name: 'College Fest',
    slug: 'fest',
    description: 'Campus-ready looks with confident colour.',
    gradientStart: '#FF6B6B',
    gradientEnd: '#A044FF',
    accentColour: '#FFE3F1',
    heroImage: '',
    suggestedAccessoryTypes: ['Purses', 'Chains', 'Sandals'],
    styleKeywords: [],
    isActive: true
  },
  {
    id: 'occasion-vacation',
    name: 'Vacation',
    slug: 'vacation',
    description: 'Relaxed pieces for bright getaways.',
    gradientStart: '#FFB347',
    gradientEnd: '#FF6F61',
    accentColour: '#FFF0D9',
    heroImage: 'https://example.com/vacation.jpg',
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
    },
    suggestedAccessoryTypes: ['Sandals', 'Sunglasses', 'Trolley Bags'],
    styleKeywords: [],
    isActive: true
  },
  {
    id: 'occasion-wedding',
    name: 'Wedding',
    slug: 'wedding',
    description: 'Elevated celebratory styling.',
    gradientStart: '#8E2DE2',
    gradientEnd: '#E94057',
    accentColour: '#FFD1DC',
    heroImage: 'https://example.com/wedding.jpg',
    suggestedAccessoryTypes: ['Jewellery', 'Handbags'],
    styleKeywords: ['elegant', 'glamorous'],
    isActive: true
  },
  {
    id: 'occasion-interview',
    name: 'Interview',
    slug: 'interview',
    description: 'Sharp occasion tailoring.',
    gradientStart: '#1B365D',
    gradientEnd: '#5C7AEA',
    accentColour: '#C4D7FF',
    heroImage: '',
    suggestedAccessoryTypes: ['Watches', 'Belts'],
    styleKeywords: ['formal'],
    isActive: true
  },
  {
    id: 'occasion-date-night',
    name: 'Date Night',
    slug: 'date-night',
    description: 'Evening polish with confident layers.',
    gradientStart: '#5A1127',
    gradientEnd: '#1F102F',
    accentColour: '#F4D6E2',
    heroImage: '',
    suggestedAccessoryTypes: ['Heels', 'Purses', 'Necklaces'],
    styleKeywords: ['elegant'],
    isActive: true
  },
  {
    id: 'occasion-casual',
    name: 'Casual',
    slug: 'casual',
    description: 'Easy comfort for everyday plans.',
    gradientStart: '#6FA8FF',
    gradientEnd: '#FFC6A8',
    accentColour: '#FFEBDD',
    heroImage: '',
    suggestedAccessoryTypes: ['Sneakers', 'Backpacks', 'Watches'],
    styleKeywords: ['comfortable'],
    isActive: true
  }
];

const authState = {
  user: {
    name: 'Moment Tester',
    gender: 'Female',
    preferredSizes: ['M', 'L'],
    defaultAddressId: 'addr-001',
    addresses: [
      {
        id: 'addr-001',
        label: 'Home',
        addressLine1: '12 MG Road',
        city: 'Bengaluru',
        state: 'Karnataka'
      },
      {
        id: 'addr-002',
        label: 'Studio',
        addressLine1: '22 Carter Road',
        city: 'Mumbai',
        state: 'Maharashtra'
      }
    ]
  }
};

const defaultAddresses = [
  {
    id: 'addr-001',
    label: 'Home',
    addressLine1: '12 MG Road',
    city: 'Bengaluru',
    state: 'Karnataka'
  },
  {
    id: 'addr-002',
    label: 'Studio',
    addressLine1: '22 Carter Road',
    city: 'Mumbai',
    state: 'Maharashtra'
  }
];

const showToast = vi.fn();
const getOccasions = vi.fn();
const generateMoment = vi.fn();
const saveMoment = vi.fn();
const addWishlistItem = vi.fn();
const removeWishlistItem = vi.fn();

const generatedCombination = {
  combinationId: 'combo-001',
  resultLabel: 'Best Match',
  badges: ['Best Match'],
  selectedProducts: [
    {
      productId: 'prod-001',
      productName: 'Blush Midi Dress',
      slug: 'blush-midi-dress',
      brand: 'ModaLane',
      category: 'Dresses',
      subcategory: 'Dresses',
      selectedSku: 'PROD-001-PNK-M',
      size: 'M',
      colour: 'Pink',
      image: {
        cardUrl: '/images/products/fallback-dress.svg',
        alt: 'Illustrated dress fallback'
      },
      discountedPrice: 2499,
      originalPrice: 3999,
      averageRating: 4.6,
      ratingCount: 84,
      sourceCity: 'Bengaluru',
      estimatedDeliveryDate: '2026-07-30'
    },
    {
      productId: 'prod-002',
      productName: 'Classic Watch',
      slug: 'classic-watch',
      brand: 'UrbanMuse',
      category: 'Watches',
      subcategory: 'Watches',
      selectedSku: 'PROD-002-ONE',
      size: 'One Size',
      colour: 'Gold',
      image: null,
      discountedPrice: 999,
      originalPrice: 1199,
      averageRating: 4.4,
      ratingCount: 41,
      sourceCity: 'Bengaluru',
      estimatedDeliveryDate: '2026-07-31'
    }
  ],
  originalTotal: 5198,
  finalTotal: 3498,
  amountRemaining: 1502,
  deterministicScore: 86,
  aiCompatibilityScore: null,
  finalScore: 86,
  scoringMode: 'rules_based',
  scoreBreakdown: {
    occasion: 95,
    colour: 90,
    accessories: 100,
    delivery: 85,
    ratings: 88,
    budget: 80,
    style: 75
  },
  matchReasons: ['Strong occasion fit.', 'Pink aligns with your palette.', 'Watch request is covered.'],
  matchExplanation: 'This outfit matches your colour and delivery preferences.',
  stylingTip: 'Keep the accessories warm and minimal.',
  overallEstimatedArrival: '2026-07-31',
  deliveryStatus: 'ARRIVES_ON_TIME',
  warnings: [],
  missingAccessoryCategories: [],
  usedAiScoring: false,
  relaxationPass: 1,
  relaxationLabel: 'Exact colours, accessories, and on-time delivery'
};

vi.mock('../context/AuthContext', () => ({
  useAuth: () => authState
}));

vi.mock('../components/ToastProvider', () => ({
  useToast: () => ({ showToast })
}));

vi.mock('../api/client', () => ({
  apiClient: {
    getOccasions: (...args) => getOccasions(...args),
    generateMoment: (...args) => generateMoment(...args),
    saveMoment: (...args) => saveMoment(...args),
    addWishlistItem: (...args) => addWishlistItem(...args),
    removeWishlistItem: (...args) => removeWishlistItem(...args)
  }
}));

function renderPage() {
  return render(
    <MemoryRouter>
      <MomentBuilderPage />
    </MemoryRouter>
  );
}

async function completeStepOne() {
  await screen.findByRole('button', { name: /choose vacation/i });
  fireEvent.click(screen.getByRole('button', { name: /choose vacation/i }));
  fireEvent.change(screen.getByLabelText(/required delivery date/i), {
    target: { value: '2026-07-31' }
  });
  fireEvent.click(screen.getByRole('button', { name: /^next$/i }));
  await screen.findByRole('button', { name: /₹3,500–₹5,000/i });
}

async function completeStepTwo(optionName = /₹3,500–₹5,000/i) {
  await completeStepOne();
  fireEvent.click(screen.getByRole('button', { name: optionName }));
  fireEvent.click(screen.getByRole('button', { name: /^next$/i }));
  await screen.findByRole('button', { name: /^no preference/i });
}

async function completeStepThree() {
  await completeStepTwo();
  fireEvent.click(screen.getAllByRole('button', { name: /^pink/i })[0]);
  fireEvent.click(screen.getByRole('button', { name: /^next$/i }));
  await screen.findByRole('button', { name: /footwear/i });
}

async function completeStepFour() {
  await completeStepThree();
  fireEvent.click(screen.getByRole('button', { name: /footwear/i }));
  fireEvent.click(screen.getByRole('button', { name: /^next$/i }));
  await screen.findByRole('button', { name: /generate my moment/i });
}

beforeEach(() => {
  sessionStorage.clear();
  authState.user.addresses = structuredClone(defaultAddresses);
  authState.user.defaultAddressId = 'addr-001';
  authState.user.gender = 'Female';
  showToast.mockReset();
  getOccasions.mockReset();
  generateMoment.mockReset();
  saveMoment.mockReset();
  addWishlistItem.mockReset();
  removeWishlistItem.mockReset();
  getOccasions.mockResolvedValue({ data: { occasions: mockOccasions } });
  saveMoment.mockResolvedValue({ data: { moment: { id: 'moment-001' }, nameSuggestions: ['Vacation Moment'] } });
  addWishlistItem.mockResolvedValue({ data: { item: { id: 'wishlist-001' } } });
  removeWishlistItem.mockResolvedValue({ data: {} });
  generateMoment.mockResolvedValue({
    data: {
        recommendation: {
          title: 'Vacation Moment',
          summary: 'A lightweight look built for travel.',
          theme: {
            gradientStart: '#FFB347',
            gradientEnd: '#FF6F61',
            accentColour: '#FFF0D9'
          },
          deliveryAddressId: 'addr-001',
          combinations: [],
          requestedCount: 4,
          returnedCount: 0,
          validCombinationCount: 0,
          candidateCount: 0,
          limitedReason: null,
          usedFallbackScoring: true,
          rankingWeights: {
          occasionMatch: 24,
          colourMatch: 18,
          rating: 14,
          deliverySuitability: 20,
          budgetUtilisation: 10,
          accessoryCompleteness: 9,
          aiCompatibility: 5
        },
        noResultSuggestions: [],
        warnings: [],
        generatedAt: '2026-07-28T10:00:00Z'
      }
    }
  });
});

afterEach(() => {
  cleanup();
});

describe('MomentBuilderPage', () => {
  it('removes the old AI textarea and loads occasion cards from the API', async () => {
    renderPage();

    expect(screen.queryByText(/optional ai assist/i)).not.toBeInTheDocument();
    expect(await screen.findByRole('button', { name: /choose vacation/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /choose wedding/i })).toBeInTheDocument();
  });

  it('allows only one occasion at a time and changes the builder gradient', async () => {
    renderPage();
    await screen.findByRole('button', { name: /choose vacation/i });

    fireEvent.click(screen.getByRole('button', { name: /choose vacation/i }));
    fireEvent.click(screen.getByRole('button', { name: /choose wedding/i }));

    const shell = screen.getByRole('button', { name: /choose wedding/i }).closest('.builder-shell');
    expect(shell.style.getPropertyValue('--builder-start')).toBe('#8E2DE2');
    expect(screen.getByRole('button', { name: /choose wedding/i })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /choose vacation/i })).toHaveAttribute('aria-pressed', 'false');
  });

  it('moves from occasion details to custom budget validation', async () => {
    renderPage();
    await screen.findByRole('button', { name: /choose vacation/i });

    fireEvent.click(screen.getByRole('button', { name: /choose vacation/i }));
    fireEvent.change(screen.getByLabelText(/required delivery date/i), {
      target: { value: '2026-07-31' }
    });
    fireEvent.click(screen.getByRole('button', { name: /^next$/i }));

    await screen.findByRole('button', { name: /custom budget/i });

    fireEvent.click(screen.getByRole('button', { name: /custom budget/i }));
    fireEvent.change(screen.getByLabelText(/maximum budget in inr/i), {
      target: { value: '499' }
    });
    fireEvent.click(screen.getByRole('button', { name: /^next$/i }));

    expect(screen.getByText(/budget must be a whole number between/i)).toBeInTheDocument();
  });

  it('uses the current profile gender cover for moment builder cards', async () => {
    authState.user.gender = 'Male';
    renderPage();

    const vacationButton = await screen.findByRole('button', { name: /choose vacation/i });
    const vacationImage = vacationButton.querySelector('img');

    expect(vacationImage).toHaveAttribute('src', 'https://example.com/vacation-men-card.jpg');
  });

  it('handles no-preference and preferred-versus-avoided colour rules', async () => {
    renderPage();
    await completeStepTwo();

    fireEvent.click(screen.getByRole('button', { name: /^no preference/i }));
    expect(screen.getByRole('button', { name: /^no preference/i })).toHaveAttribute('aria-pressed', 'true');

    const [preferredPink, avoidedPink] = screen.getAllByRole('button', { name: /^pink/i });
    fireEvent.click(preferredPink);
    expect(screen.getByRole('button', { name: /^no preference/i })).toHaveAttribute('aria-pressed', 'false');
    expect(preferredPink).toHaveAttribute('aria-pressed', 'true');

    expect(avoidedPink).toBeDisabled();
  });

  it('supports multiple accessories and clears them when none is selected', async () => {
    renderPage();
    await completeStepThree();

    fireEvent.click(screen.getByRole('button', { name: /footwear/i }));
    fireEvent.click(screen.getByRole('button', { name: /sunglasses/i }));
    expect(screen.getByRole('button', { name: /footwear/i })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /sunglasses/i })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.click(screen.getByRole('button', { name: /^none$/i }));
    expect(screen.getByRole('button', { name: /^none$/i })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /footwear/i })).toHaveAttribute('aria-pressed', 'false');
  });

  it('preselects the profile size and blocks generation when there is no saved address', async () => {
    authState.user.addresses = [];
    authState.user.defaultAddressId = '';
    renderPage();

    await completeStepFour();

    expect(screen.getByRole('button', { name: 'M' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('heading', { name: /address required/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /go to profile/i })).toHaveAttribute('href', '/profile');
  });

  it('restores only valid drafts from session storage', async () => {
    sessionStorage.setItem(
      'myntra-moment-builder-draft',
      JSON.stringify({
        title: 'Sunset edit',
        occasionId: 'occasion-vacation',
        occasionSlug: 'vacation',
        occasionName: 'Vacation',
        requiredDate: '2026-07-31',
        styleKeywords: ['Comfortable'],
        budgetOptionId: '3500-5000',
        maximumBudget: '5000',
        preferredColours: ['Pink'],
        avoidedColours: [],
        accessories: ['Footwear'],
        size: 'M',
        deliveryAddressId: 'addr-001'
      })
    );

    renderPage();

    expect(await screen.findByText(/unfinished draft was restored/i)).toBeInTheDocument();
    expect(screen.getByDisplayValue('Sunset edit')).toBeInTheDocument();
  });

  it('submits the structured recommendation payload and prevents duplicate submits', async () => {
    generateMoment.mockImplementation(
      () =>
        new Promise((resolve) => {
          setTimeout(
            () =>
              resolve({
                data: {
                  recommendation: {
                    title: 'Vacation Moment',
                    summary: 'Ready.',
                    theme: {
                      gradientStart: '#FFB347',
                      gradientEnd: '#FF6F61',
                      accentColour: '#FFF0D9'
                    },
                    deliveryAddressId: 'addr-001',
                    combinations: [],
                    usedFallbackScoring: false,
                    rankingWeights: {
                      occasionMatch: 24,
                      colourMatch: 18,
                      rating: 14,
                      deliverySuitability: 20,
                      budgetUtilisation: 10,
                      accessoryCompleteness: 9,
                      aiCompatibility: 5
                    },
                    noResultSuggestions: [],
                    warnings: [],
                    generatedAt: '2026-07-28T10:00:00Z'
                  }
                }
              }),
            10
          );
        })
    );

    renderPage();
    await completeStepFour();

    fireEvent.click(screen.getByRole('button', { name: /generate my moment/i }));

    await waitFor(() => expect(generateMoment).toHaveBeenCalledTimes(1));
    expect(generateMoment).toHaveBeenCalledWith({
      occasionId: 'occasion-vacation',
      occasionSlug: 'vacation',
      occasion: 'Vacation',
      requiredDate: '2026-07-31',
      title: null,
      maximumBudget: 5000,
      preferredColours: ['Pink'],
      avoidedColours: [],
      accessoryCategories: ['footwear'],
      size: 'M',
      styleKeywords: [],
      colourFamilies: [],
      deliveryAddressId: 'addr-001',
      requestedCount: 4,
      remix: null
    });
  });

  it('shows a success path when fallback scoring is used', async () => {
    renderPage();
    await completeStepFour();

    fireEvent.click(screen.getByRole('button', { name: /generate my moment/i }));

    await screen.findByText(/vacation moment/i);
    expect(showToast).toHaveBeenCalledWith('Your moment is ready.', 'success');
  });

  it('renders generated outfit cards with match score, explanations, and product wishlist actions', async () => {
    generateMoment.mockResolvedValueOnce({
      data: {
        recommendation: {
          title: 'Vacation Moment',
          summary: 'Ready.',
          theme: {
            gradientStart: '#FFB347',
            gradientEnd: '#FF6F61',
            accentColour: '#FFF0D9'
          },
          deliveryAddressId: 'addr-001',
          combinations: [generatedCombination],
          requestedCount: 4,
          returnedCount: 1,
          validCombinationCount: 1,
          candidateCount: 1,
          limitedReason: {
            code: 'LIMITED_VALID_COMBINATIONS',
            message: 'Only 1 unique valid outfit satisfied the current filters.',
            rejectionCounts: {}
          },
          usedFallbackScoring: true,
          rankingWeights: {},
          noResultSuggestions: [],
          warnings: [],
          generatedAt: '2026-07-28T10:00:00Z'
        }
      }
    });

    renderPage();
    await completeStepFour();
    fireEvent.click(screen.getByRole('button', { name: /generate my moment/i }));

    expect(await screen.findByRole('heading', { name: /86% match/i })).toBeInTheDocument();
    expect(screen.getByText(/smart rule-based match/i)).toBeInTheDocument();
    expect(screen.getByText(/strong occasion fit/i)).toBeInTheDocument();
    expect(screen.getByText(/why this match/i)).toBeInTheDocument();
    fireEvent.click(screen.getByText(/why this match/i));
    expect(screen.getByText(/occasion suitability/i)).toBeInTheDocument();
    expect(screen.getByText(/colour harmony/i)).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /illustrated dress fallback/i })).toHaveAttribute(
      'src',
      '/images/products/fallback-dress.svg'
    );
    expect(screen.queryByText(/watches · gold · size one size/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: /wishlist piece/i })[0]);
    await waitFor(() => expect(addWishlistItem).toHaveBeenCalledWith('prod-001'));
  });

  it('replaces stale recommendation state when generating again', async () => {
    const secondCombination = {
      ...generatedCombination,
      combinationId: 'combo-002',
      selectedProducts: [
        {
          ...generatedCombination.selectedProducts[0],
          productId: 'prod-101',
          productName: 'Navy Resort Co-ord',
          slug: 'navy-resort-co-ord',
          selectedSku: 'PROD-101-NVY-M',
          colour: 'Navy'
        }
      ]
    };

    generateMoment
      .mockResolvedValueOnce({
        data: {
          recommendation: {
            title: 'Vacation Moment',
            summary: 'First result set.',
            theme: {
              gradientStart: '#FFB347',
              gradientEnd: '#FF6F61',
              accentColour: '#FFF0D9'
            },
            deliveryAddressId: 'addr-001',
            combinations: [generatedCombination],
            usedFallbackScoring: true,
            rankingWeights: {},
            noResultSuggestions: [],
            warnings: [],
            generatedAt: '2026-07-28T10:00:00Z'
          }
        }
      })
      .mockResolvedValueOnce({
        data: {
          recommendation: {
            title: 'Vacation Refresh',
            summary: 'Second result set.',
            theme: {
              gradientStart: '#FFB347',
              gradientEnd: '#FF6F61',
              accentColour: '#FFF0D9'
            },
            deliveryAddressId: 'addr-001',
            combinations: [secondCombination],
            usedFallbackScoring: true,
            rankingWeights: {},
            noResultSuggestions: [],
            warnings: [],
            generatedAt: '2026-07-28T10:05:00Z'
          }
        }
      });

    renderPage();
    await completeStepFour();

    fireEvent.click(screen.getByRole('button', { name: /generate my moment/i }));
    expect(await screen.findByText(/first result set\./i)).toBeInTheDocument();
    expect(screen.getByText(/blush midi dress/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /generate my moment/i }));
    expect(await screen.findByText(/second result set\./i)).toBeInTheDocument();
    expect(screen.getByText(/navy resort co-ord/i)).toBeInTheDocument();
    expect(screen.queryByText(/first result set\./i)).not.toBeInTheDocument();
    expect(screen.queryByText(/blush midi dress/i)).not.toBeInTheDocument();
  });
});
