import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import ProductImage from './ProductImage';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('ProductImage', () => {
  it('uses the backend card URL and descriptive alt text', () => {
    render(
      <ProductImage
        image={{
          cardUrl: 'https://cdn.example.com/dress-card.webp',
          alt: 'Pink wedding dress'
        }}
        category="Dresses"
        productName="Pink Dress"
      />
    );

    const image = screen.getByRole('img', { name: /pink wedding dress/i });
    expect(image).toHaveAttribute('src', 'https://cdn.example.com/dress-card.webp');
  });

  it('switches broken images to a category fallback without using size text', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    render(
      <ProductImage
        image={{
          cardUrl: 'https://res.cloudinary.com/demo/image/upload/fake.jpg',
          alt: 'Broken dress'
        }}
        category="Dresses"
        productName="Midi Dress"
      />
    );

    const image = screen.getByRole('img', { name: /broken dress/i });
    fireEvent.error(image);
    fireEvent.error(image);

    expect(image).toHaveAttribute('src', '/images/products/fallback-dress.svg');
    expect(image).toHaveAccessibleName(/illustrated dresses fallback for midi dress/i);
    expect(screen.queryByText('M')).not.toBeInTheDocument();
    expect(warn).toHaveBeenCalledTimes(1);
  });
});
