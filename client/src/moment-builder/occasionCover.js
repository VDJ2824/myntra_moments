export function normalizeProfileGender(value) {
  const normalized = String(value ?? '').trim().toLowerCase();
  if (['woman', 'female', 'women'].includes(normalized)) {
    return 'Women';
  }
  if (['man', 'male', 'men'].includes(normalized)) {
    return 'Men';
  }
  return null;
}

function isCloudinaryImage(image) {
  return Boolean(image?.publicId && image?.url?.includes('/image/upload/'));
}

function faceAwareCardUrl(image) {
  if (!isCloudinaryImage(image)) {
    return '';
  }
  const marker = '/image/upload/';
  const [prefix, suffix] = image.url.split(marker);
  if (!prefix || !suffix) {
    return '';
  }
  return `${prefix}${marker}c_fill,g_auto:faces,f_auto,h_900,q_auto,w_720/${suffix}`;
}

function imageVariantUrl(image, variant = 'card') {
  if (!image) {
    return '';
  }
  if (typeof image === 'string') {
    return image;
  }
  if (variant === 'card') {
    return (
      faceAwareCardUrl(image) ||
      image.cardUrl ||
      image.optimizedUrls?.card ||
      image.url ||
      ''
    );
  }
  if (variant === 'thumbnail') {
    return image.thumbnailUrl ?? image.optimizedUrls?.thumbnail ?? image.url ?? '';
  }
  if (variant === 'detail') {
    return image.detailUrl ?? image.optimizedUrls?.detail ?? image.url ?? '';
  }
  if (variant === 'hero') {
    return image.optimizedUrls?.hero ?? image.url ?? '';
  }
  return image.cardUrl ?? image.thumbnailUrl ?? image.detailUrl ?? image.url ?? '';
}

export function getOccasionCover(occasion, profileGender, variant = 'card') {
  if (!occasion) {
    return '';
  }

  const normalizedGender = normalizeProfileGender(profileGender);
  const genderImage = normalizedGender ? occasion.heroImages?.[normalizedGender] : null;

  return (
    imageVariantUrl(genderImage, variant) ||
    imageVariantUrl(occasion.heroImage, variant) ||
    (typeof occasion.heroImage === 'string' ? occasion.heroImage : '') ||
    ''
  );
}
