import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api/client';
import StatusView from '../components/StatusView';
import { useToast } from '../components/ToastProvider';

function formatDate(value) {
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(value));
}

export default function SavedMomentsPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [moments, setMoments] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });
  const [expandedId, setExpandedId] = useState(null);

  useEffect(() => {
    let ignore = false;

    async function loadMoments() {
      try {
        const response = await apiClient.getMoments();
        if (!ignore) {
          setMoments(response.data.moments);
          setStatus({ isLoading: false, error: '' });
        }
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadMoments();
    return () => {
      ignore = true;
    };
  }, []);

  async function handleDelete(momentId) {
    if (!window.confirm('Delete this saved moment?')) {
      return;
    }
    await apiClient.deleteMoment(momentId);
    setMoments((current) => current.filter((moment) => moment.id !== momentId));
    showToast('Saved moment deleted.', 'success');
  }

  async function handleRename(moment) {
    const nextName = window.prompt('Rename this moment', moment.name);
    if (!nextName || nextName === moment.name) {
      return;
    }
    const response = await apiClient.renameMoment(moment.id, { name: nextName });
    setMoments((current) => current.map((item) => (item.id === moment.id ? response.data.moment : item)));
    showToast('Moment renamed.', 'success');
  }

  async function handleRecreate(momentId) {
    const response = await apiClient.recreateMoment(momentId);
    navigate('/moments/builder', {
      state: {
        recreatedMoment: response.data.recommendation,
        recreateWarnings: response.data.warnings
      }
    });
  }

  if (status.isLoading) {
    return <StatusView title="Loading saved moments" message="Fetching your stored outfit selections." />;
  }

  if (status.error) {
    return <StatusView title="Saved moments unavailable" message={status.error} tone="error" />;
  }

  if (!moments.length) {
    return <StatusView title="No saved moments yet" message="Save a recommendation you explicitly accept to see it here." actionLabel="Start a Moment" actionHref="/moments/builder" />;
  }

  return (
    <section className="stack">
      <div className="page-heading split-heading">
        <div>
          <p className="eyebrow">Saved Moments</p>
          <h2>Your verified recommendation picks, saved with snapshots.</h2>
        </div>
      </div>
      <div className="card-grid address-grid">
        {moments.map((moment) => {
          const expanded = expandedId === moment.id;
          return (
            <article key={moment.id} className="feature-card">
              <p className="eyebrow">{moment.occasion}</p>
              <h3>{moment.name}</h3>
              <p>Saved on {formatDate(moment.createdAt)} for {formatDate(moment.requiredDate)}</p>
              <p>Total saved: ₹{Math.round(moment.selectedCombination.totalPriceAtSelection)}</p>
              <p>Delivery: {moment.selectedCombination.deliveryEstimateSnapshot.deliveryStatus}</p>
              <div className="inline-actions wrap-actions">
                <button type="button" className="ghost-button compact-button" onClick={() => setExpandedId(expanded ? null : moment.id)}>
                  {expanded ? 'Hide details' : 'View details'}
                </button>
                <button type="button" className="ghost-button compact-button" onClick={() => handleRename(moment)}>
                  Rename
                </button>
                <button type="button" className="ghost-button compact-button" onClick={() => handleRecreate(moment.id)}>
                  Recreate
                </button>
                <button type="button" className="primary-button compact-button" onClick={() => handleDelete(moment.id)}>
                  Delete
                </button>
              </div>
              {expanded ? (
                <div className="builder-selected-list">
                  {moment.selectedCombination.selectedProducts.map((product) => (
                    <article key={product.selectedSku} className="mini-card builder-selected-item">
                      <div className="card-copy">
                        <p className="eyebrow">{product.brand}</p>
                        <h3>{product.productName}</h3>
                        <p>{product.category} · {product.colour} · {product.size}</p>
                        <p>Price at selection: ₹{Math.round(product.priceAtSelection)}</p>
                      </div>
                    </article>
                  ))}
                </div>
              ) : null}
            </article>
          );
        })}
      </div>
    </section>
  );
}
