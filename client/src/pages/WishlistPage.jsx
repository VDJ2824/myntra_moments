import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api/client';
import ImageWithFallback from '../components/ImageWithFallback';
import StatusView from '../components/StatusView';
import { useToast } from '../components/ToastProvider';

export default function WishlistPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });

  useEffect(() => {
    let ignore = false;

    async function loadWishlist() {
      try {
        const response = await apiClient.getWishlist();
        if (!ignore) {
          setItems(response.data.items);
          setStatus({ isLoading: false, error: '' });
        }
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadWishlist();
    return () => {
      ignore = true;
    };
  }, []);

  async function handleRemove(productId) {
    await apiClient.removeWishlistItem(productId);
    setItems((current) => current.filter((item) => item.productId !== productId));
    showToast('Removed from wishlist.', 'success');
  }

  function handleStartMoment(item) {
    navigate('/moments/builder', {
      state: {
        wishlistPrefill: {
          preferredColours: item.availableColours.slice(0, 2),
          styleKeywords: [item.category.toLowerCase()],
          accessories: item.subcategory === 'Footwear' ? ['Footwear'] : []
        }
      }
    });
  }

  if (status.isLoading) {
    return <StatusView title="Loading wishlist" message="Fetching your saved products and live availability." />;
  }

  if (status.error) {
    return <StatusView title="Wishlist unavailable" message={status.error} tone="error" />;
  }

  if (!items.length) {
    return <StatusView title="Your wishlist is empty" message="Save pieces from a generated recommendation to keep them in view here." actionLabel="Start a Moment" actionHref="/moments/builder" />;
  }

  return (
    <section className="stack">
      <div className="page-heading">
        <p className="eyebrow">Wishlist</p>
        <h2>Saved products with live price and availability context.</h2>
      </div>
      <div className="card-grid product-grid">
        {items.map((item) => (
          <article key={item.id} className="feature-card product-card">
            <ImageWithFallback
              src={item.primaryImage?.optimizedUrls?.card ?? item.primaryImage?.url}
              alt={item.productName}
              className="product-image"
              placeholderLabel={item.productName[0]}
            />
            <div className="card-copy">
              <p className="eyebrow">{item.brand}</p>
              <h3>{item.productName}</h3>
              <p>{item.category} · {item.subcategory}</p>
              <div className="price-row">
                <strong>₹{Math.round(item.currentPrice)}</strong>
                <span>₹{Math.round(item.priceWhenWishlisted)}</span>
              </div>
              <p>{item.isAvailable ? 'Currently available' : 'Currently unavailable'}</p>
              <p>Sizes: {item.availableSizes.join(', ') || 'None'}</p>
              <p>Colours: {item.availableColours.join(', ') || 'None'}</p>
              <div className="inline-actions wrap-actions">
                <button type="button" className="ghost-button compact-button" onClick={() => handleStartMoment(item)}>
                  Start a Moment
                </button>
                <button type="button" className="primary-button compact-button" onClick={() => handleRemove(item.productId)}>
                  Remove
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
