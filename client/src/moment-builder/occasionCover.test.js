import { describe, expect, it } from 'vitest';
import { getOccasionCover, normalizeProfileGender } from './occasionCover';

function buildImage(urlBase) {
  return {
    url: `${urlBase}.jpg`,
    optimizedUrls: {
      thumbnail: `${urlBase}-thumb.jpg`,
      card: `${urlBase}-card.jpg`,
      hero: `${urlBase}-hero.jpg`,
      detail: `${urlBase}-detail.jpg`
    },
    thumbnailUrl: `${urlBase}-thumb.jpg`,
    cardUrl: `${urlBase}-card.jpg`,
    detailUrl: `${urlBase}-detail.jpg`
  };
}

const occasion = {
  id: 'occasion-wedding',
  name: 'Wedding',
  heroImage: buildImage('https://cdn.example.com/default'),
  heroImages: {
    Women: buildImage('https://cdn.example.com/women'),
    Men: buildImage('https://cdn.example.com/men')
  }
};

describe('occasionCover', () => {
  it('normalizes women aliases', () => {
    expect(normalizeProfileGender('Woman')).toBe('Women');
    expect(normalizeProfileGender('Female')).toBe('Women');
    expect(normalizeProfileGender('women')).toBe('Women');
  });

  it('normalizes men aliases', () => {
    expect(normalizeProfileGender('Man')).toBe('Men');
    expect(normalizeProfileGender('Male')).toBe('Men');
    expect(normalizeProfileGender('men')).toBe('Men');
  });

  it('returns null for blank or unsupported values', () => {
    expect(normalizeProfileGender('')).toBeNull();
    expect(normalizeProfileGender('Unisex')).toBeNull();
    expect(normalizeProfileGender(undefined)).toBeNull();
  });

  it('selects the women cover when the profile is female', () => {
    expect(getOccasionCover(occasion, 'Female', 'card')).toBe('https://cdn.example.com/women-card.jpg');
  });

  it('selects the men cover when the profile is male', () => {
    expect(getOccasionCover(occasion, 'Male', 'card')).toBe('https://cdn.example.com/men-card.jpg');
  });

  it('falls back to the default hero image when gender is missing', () => {
    expect(getOccasionCover(occasion, '', 'card')).toBe('https://cdn.example.com/default-card.jpg');
  });

  it('falls back to the default hero image when the selected gender cover is missing', () => {
    const missingMenOccasion = {
      ...occasion,
      heroImages: {
        Women: occasion.heroImages.Women,
        Men: null
      }
    };

    expect(getOccasionCover(missingMenOccasion, 'Men', 'card')).toBe(
      'https://cdn.example.com/default-card.jpg'
    );
  });
});
