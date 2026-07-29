import { useEffect, useMemo, useState } from 'react';

const FALLBACK_BY_CATEGORY = {
  dress: 'dress',
  dresses: 'dress',
  'formal-dress': 'dress',
  'ethnic-dress': 'dress',
  gown: 'dress',
  gowns: 'dress',
  saree: 'saree',
  sarees: 'saree',
  lehenga: 'lehenga',
  lehengas: 'lehenga',
  kurta: 'kurta',
  kurtas: 'kurta',
  'kurta-set': 'kurta',
  'kurta-sets': 'kurta',
  shirt: 'shirt',
  shirts: 'shirt',
  'formal-shirt': 'shirt',
  't-shirt': 'shirt',
  top: 'shirt',
  trousers: 'trousers',
  jeans: 'trousers',
  skirt: 'trousers',
  shorts: 'trousers',
  footwear: 'footwear',
  handbag: 'handbag',
  handbags: 'handbag',
  backpack: 'handbag',
  'trolley-bag': 'handbag',
  jewellery: 'jewellery',
  jewelry: 'jewellery',
  watch: 'watch',
  watches: 'watch',
  sunglasses: 'sunglasses'
};

function canonicalCategory(category = '') {
  return category.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

function fallbackSrc(category) {
  const key = FALLBACK_BY_CATEGORY[canonicalCategory(category)] ?? 'generic';
  return `/images/products/fallback-${key}.svg`;
}

function selectImage(images = []) {
  const validImages = images.filter((image) => image?.cardUrl || image?.optimizedUrls?.card || image?.url);
  return validImages.find((image) => image.isPrimary) ?? validImages[0] ?? null;
}

export default function ProductImage({
  images = [],
  image = null,
  category = '',
  productName = 'Product',
  variantColour = '',
  className = '',
  loading = 'lazy'
}) {
  const selected = image ?? selectImage(images);
  const selectedSrc = selected?.cardUrl ?? selected?.optimizedUrls?.card ?? selected?.url ?? fallbackSrc(category);
  const [src, setSrc] = useState(selectedSrc);
  const [failed, setFailed] = useState(false);
  const alt = selected?.alt || [variantColour, productName].filter(Boolean).join(' ') || 'Product image';
  const localFallbackSrc = useMemo(() => fallbackSrc(category), [category]);

  useEffect(() => {
    setFailed(false);
    setSrc(selectedSrc);
  }, [selectedSrc]);

  function handleError() {
    if (!failed) {
      if (import.meta.env.DEV) {
        console.warn('Product image failed to load:', src);
      }
      setFailed(true);
      setSrc(localFallbackSrc);
    }
  }

  return (
    <div className={`product-image-frame ${className}`.trim()}>
      <div className="product-image-skeleton" aria-hidden="true" />
      <img
        src={src}
        alt={failed ? `Illustrated ${category || 'product'} fallback for ${productName}` : alt}
        loading={loading}
        onError={handleError}
      />
    </div>
  );
}
