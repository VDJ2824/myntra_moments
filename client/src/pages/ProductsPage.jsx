import { useEffect, useMemo, useState } from 'react';
import { apiClient } from '../api/client';
import ProductImage from '../components/ProductImage';
import StatusView from '../components/StatusView';

const PAGE_SIZE = 50;

function ProductCatalogueCard({ product }) {
  return (
    <article className="feature-card catalogue-product-card">
      <ProductImage
        image={product.primaryImage}
        category={product.category}
        productName={product.name}
        variantColour={product.colours?.[0]}
        className="catalogue-product-image"
      />
      <div className="card-copy catalogue-product-copy">
        <p className="eyebrow">{product.brand}</p>
        <h3>{product.name}</h3>
        <p>{[product.category, product.colours?.join(', ')].filter(Boolean).join(' · ')}</p>
        <div className="price-row">
          <strong>₹{Math.round(product.discountedPrice)}</strong>
          <span>₹{Math.round(product.originalPrice)}</span>
        </div>
      </div>
    </article>
  );
}

export default function ProductsPage() {
  const [products, setProducts] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });

  useEffect(() => {
    let ignore = false;

    async function loadProducts() {
      try {
        const response = await apiClient.getProducts({ pageSize: PAGE_SIZE, sort: 'newest' });
        if (!ignore) {
          setProducts(response.data.products ?? []);
          setStatus({ isLoading: false, error: '' });
        }
      } catch (error) {
        if (!ignore) {
          setStatus({ isLoading: false, error: error.message });
        }
      }
    }

    loadProducts();

    return () => {
      ignore = true;
    };
  }, []);

  const counts = useMemo(() => {
    const byOccasion = products.reduce((accumulator, product) => {
      (product.occasions ?? []).forEach((occasion) => {
        accumulator[occasion] = (accumulator[occasion] ?? 0) + 1;
      });
      return accumulator;
    }, {});
    return Object.entries(byOccasion);
  }, [products]);

  if (status.isLoading) {
    return <StatusView title="Loading products" message="Fetching every catalogue piece available right now." />;
  }

  if (status.error) {
    return <StatusView title="Products unavailable" message={status.error} tone="error" />;
  }

  return (
    <section className="stack">
      <div className="page-heading split-heading">
        <div>
          <p className="eyebrow">Catalogue</p>
          <h2>Browse every product available for your moments.</h2>
          <p>Explore the live catalogue used by the recommendation engine for Wedding and Interview looks.</p>
        </div>
        <div className="catalogue-counts" aria-label="Catalogue counts by occasion">
          {counts.map(([occasion, count]) => (
            <span key={occasion}>{occasion}: {count}</span>
          ))}
        </div>
      </div>

      {!products.length ? (
        <StatusView title="No products yet" message="Catalogue products will appear here after seeding." />
      ) : (
        <div className="card-grid product-grid catalogue-product-grid">
          {products.map((product) => (
            <ProductCatalogueCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </section>
  );
}
