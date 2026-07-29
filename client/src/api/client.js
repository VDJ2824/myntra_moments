function getApiBaseUrl() {
  if (import.meta.env.DEV) {
    return '/api';
  }

  return import.meta.env.VITE_API_BASE_URL ?? '/api';
}

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData;
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: 'include',
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options.headers ?? {})
    },
    ...options
  });

  const payload = await response.json().catch(() => ({
    success: false,
    message: 'Unable to parse server response.'
  }));

  if (!response.ok || payload.success === false) {
    const error = new Error(payload.message || 'Request failed.');
    error.status = response.status;
    error.payload = payload;
    throw error;
  }

  return payload;
}

function toQueryString(params = {}) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') {
      return;
    }
    search.set(key, value);
  });
  const query = search.toString();
  return query ? `?${query}` : '';
}

export const apiClient = {
  register(data) {
    return request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  login(data) {
    return request('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  getCurrentUser() {
    return request('/auth/me');
  },
  logout() {
    return request('/auth/logout', {
      method: 'POST'
    });
  },
  getProfile() {
    return request('/profile/me');
  },
  updateProfile(data) {
    return request('/profile/me', {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  addAddress(data) {
    return request('/profile/me/addresses', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  updateAddress(addressId, data) {
    return request(`/profile/me/addresses/${addressId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  deleteAddress(addressId, replacementAddressId) {
    return request(`/profile/me/addresses/${addressId}`, {
      method: 'DELETE',
      body: JSON.stringify({ replacementAddressId })
    });
  },
  setDefaultAddress(addressId) {
    return request('/profile/me/addresses/default', {
      method: 'POST',
      body: JSON.stringify({ addressId })
    });
  },
  extractPreferences(data) {
    return request('/ai/extract-preferences', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  modifyRecommendation(data) {
    return request('/ai/modify-recommendation', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  generateMoment(data) {
    return request('/recommendations/generate', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  getMoments() {
    return request('/moments');
  },
  saveMoment(data) {
    return request('/moments', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  renameMoment(momentId, data) {
    return request(`/moments/${momentId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  updateMomentStatus(momentId, data) {
    return request(`/moments/${momentId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  recreateMoment(momentId) {
    return request(`/moments/${momentId}/recreate`, {
      method: 'POST'
    });
  },
  remixMoment(momentId) {
    return request(`/moments/${momentId}/remix`, {
      method: 'POST'
    });
  },
  getRemixAlternatives(momentId, productId, params) {
    return request(
      `/moments/${momentId}/items/${productId}/alternatives${toQueryString(params)}`
    );
  },
  saveMomentRemix(momentId, data) {
    return request(`/moments/${momentId}/remix/save`, {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  getWishlist() {
    return request('/wishlist');
  },
  addWishlistItem(productId) {
    return request(`/wishlist/${productId}`, {
      method: 'POST'
    });
  },
  removeWishlistItem(productId) {
    return request(`/wishlist/${productId}`, {
      method: 'DELETE'
    });
  },
  getHomepage() {
    return request('/homepage');
  },
  getOccasions() {
    return request('/occasions');
  },
  getProducts(params) {
    return request(`/products${toQueryString(params)}`);
  },
  getProduct(slug) {
    return request(`/products/${slug}`);
  },
  getReviewSummary(productId) {
    return request(`/products/${productId}/review-summary`);
  },
  getAdminProducts() {
    return request('/admin/products');
  },
  createAdminProduct(data) {
    return request('/admin/products', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  updateAdminProduct(productId, data) {
    return request(`/admin/products/${productId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  replaceProductVariants(productId, variants) {
    return request(`/admin/products/${productId}/variants`, {
      method: 'PATCH',
      body: JSON.stringify({ variants })
    });
  },
  uploadProductImage(productId, { file, alt, isPrimary }) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('alt', alt ?? '');
    formData.append('isPrimary', String(Boolean(isPrimary)));
    return request(`/admin/products/${productId}/images`, {
      method: 'POST',
      body: formData
    });
  },
  updateInventory(sku, data) {
    return request(`/admin/inventory/${sku}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  getDeliveryRules() {
    return request('/admin/delivery-rules');
  },
  updateDeliveryRule(data) {
    return request('/admin/delivery-rules', {
      method: 'PUT',
      body: JSON.stringify(data)
    });
  },
  updateOccasion(occasionId, data) {
    return request(`/admin/occasions/${occasionId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },
  uploadOccasionImage(occasionId, file, alt) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('alt', alt ?? 'Occasion hero');
    return request(`/admin/occasions/${occasionId}/image`, {
      method: 'POST',
      body: formData
    });
  },
  getHomepageSlides() {
    return request('/admin/homepage/carousel');
  },
  saveHomepageSlide(data) {
    return request('/admin/homepage/carousel', {
      method: 'PUT',
      body: JSON.stringify(data)
    });
  },
  uploadHomepageSlideImage(slideId, file, alt) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('alt', alt ?? 'Homepage hero slide');
    return request(`/admin/homepage/carousel/${slideId}/image`, {
      method: 'POST',
      body: formData
    });
  },
  getHealth() {
    return request('/health');
  }
};
