import { useEffect, useMemo, useState } from 'react';
import ImageWithFallback from '../components/ImageWithFallback';
import { apiClient } from '../api/client';
import StatusView from '../components/StatusView';
import { useToast } from '../components/ToastProvider';
import { useAuth } from '../context/AuthContext';
import { getOccasionCover } from '../moment-builder/occasionCover';

function formatDate(value) {
  if (!value) {
    return 'Unknown';
  }
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  }).format(new Date(value));
}

function formatMoney(value) {
  return `Rs ${Math.round(Number(value) || 0)}`;
}

function productImage(product) {
  return (
    product.image?.cardUrl ??
    product.image?.optimizedUrls?.card ??
    product.image?.url ??
    '/images/products/fallback-generic.svg'
  );
}

function productRoleRank(product) {
  const category = String(product?.category ?? '').trim().toLowerCase();
  if (['t-shirt', 'shirt', 'top', 'kurta', 'dress', 'formal-shirt'].includes(category)) {
    return 0;
  }
  if (['trousers', 'jeans', 'skirt', 'shorts', 'lehenga', 'saree'].includes(category)) {
    return 1;
  }
  if (['footwear', 'shoes', 'sandals', 'heels', 'sneakers'].includes(category)) {
    return 2;
  }
  return 3;
}

function previewProducts(moment) {
  const products = [...(moment?.selectedCombination?.selectedProducts ?? [])];
  return products
    .sort((left, right) => productRoleRank(left) - productRoleRank(right))
    .slice(0, 3);
}

function toOccasionToken(value) {
  return String(value ?? '')
    .trim()
    .toLowerCase()
    .replace(/^occasion-/, '')
    .replace(/_/g, '-')
    .replace(/\s+/g, '-');
}

function cardTheme(moment, occasionMap) {
  if (moment.status === 'paused') {
    return {
      '--saved-card-start': '#d9dde4',
      '--saved-card-end': '#bcc4cf',
      '--saved-card-accent': '#eff2f6',
      '--saved-card-ink': '#27313f',
      '--saved-card-muted': '#536172'
    };
  }

  const token = toOccasionToken(moment.occasion);
  const occasion = occasionMap[token];
  if (!occasion) {
    return {
      '--saved-card-start': '#f7d7dc',
      '--saved-card-end': '#f5e6cc',
      '--saved-card-accent': '#fff7f0',
      '--saved-card-ink': '#2d1b3d',
      '--saved-card-muted': '#5b4d6b'
    };
  }

  return {
    '--saved-card-start': occasion.gradientStart,
    '--saved-card-end': occasion.gradientEnd,
    '--saved-card-accent': occasion.accentColour,
    '--saved-card-ink': '#ffffff',
    '--saved-card-muted': 'rgba(255, 255, 255, 0.86)'
  };
}

function buildDraftFromRemix(data) {
  return {
    sourceMomentId: data.moment.id,
    momentName: data.moment.name,
    previousTotal: Number(data.moment.selectedCombination.totalPriceAtSelection || 0),
    previousDeliveryStatus: data.moment.selectedCombination.deliveryEstimateSnapshot.deliveryStatus,
    previousArrival: data.moment.selectedCombination.deliveryEstimateSnapshot.overallEstimatedArrival,
    items: data.remixItems.map((item) => ({
      ...item,
      sourceSnapshot: {
        ...item
      },
      removed: false,
      changed: false,
      switched: false,
      replacementProductId: null,
      replacementSku: null
    }))
  };
}

function summarizeDraft(draft) {
  const activeItems = draft.items.filter((item) => !item.removed);
  const total = activeItems.reduce((sum, item) => sum + Number(item.currentPrice || item.savedPrice || 0), 0);
  const savings = activeItems.reduce(
    (sum, item) => sum + (Number(item.originalPrice || item.currentPrice || 0) - Number(item.currentPrice || item.savedPrice || 0)),
    0
  );
  const incomplete = draft.items.filter((item) => item.required && item.removed);
  const latestArrival = activeItems
    .map((item) => item.estimatedDeliveryDate)
    .filter(Boolean)
    .sort()
    .at(-1);
  let deliveryStatus = 'DELIVERY_UNKNOWN';
  const statuses = activeItems.map((item) => item.deliveryStatus).filter(Boolean);
  if (statuses.length) {
    if (statuses.every((value) => value === 'ARRIVES_ON_TIME')) {
      deliveryStatus = 'ARRIVES_ON_TIME';
    } else if (statuses.includes('CANNOT_ARRIVE_ON_TIME')) {
      deliveryStatus = 'CANNOT_ARRIVE_ON_TIME';
    } else if (statuses.includes('DELIVERY_RISK')) {
      deliveryStatus = 'DELIVERY_RISK';
    }
  }
  const changes = draft.items.filter(
    (item) => item.removed || item.switched || item.changed
  ).length;

  return {
    total,
    savings,
    latestArrival,
    deliveryStatus,
    missingRoles: incomplete.map((item) => item.role),
    isComplete: incomplete.length === 0,
    hasChanges: changes > 0
  };
}

function deliveryLabel(value) {
  return String(value ?? 'DELIVERY_UNKNOWN').replaceAll('_', ' ');
}

function SavedMomentPreview({ moment, occasion, profileGender, paused }) {
  const previewItems = previewProducts(moment);
  const fallbackCover = getOccasionCover(occasion, profileGender, 'card');

  if (!previewItems.length) {
    return (
      <ImageWithFallback
        src={fallbackCover}
        alt={`${moment.name} occasion cover`}
        className={`saved-moment-thumb${paused ? ' saved-moment-thumb-paused' : ''}`}
        placeholderLabel={moment.name[0]}
      />
    );
  }

  return (
    <div className={`saved-moment-preview${paused ? ' saved-moment-preview-paused' : ''}`}>
      {previewItems.map((product) => (
        <div key={product.selectedSku} className="saved-moment-preview__tile">
          <ImageWithFallback
            src={productImage(product)}
            alt={`${moment.name} saved ${product.productName}`}
            className="saved-moment-preview__image"
            placeholderLabel={product.productName?.[0] ?? 'P'}
          />
        </div>
      ))}
    </div>
  );
}

export default function SavedMomentsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [moments, setMoments] = useState([]);
  const [occasions, setOccasions] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });
  const [expandedId, setExpandedId] = useState(null);
  const [filter, setFilter] = useState('all');
  const [remixState, setRemixState] = useState({
    isOpen: false,
    isLoading: false,
    error: '',
    draft: null,
    moment: null,
    alternativesFor: null,
    alternatives: [],
    alternativesLoading: false
  });

  useEffect(() => {
    let ignore = false;

    async function load() {
      try {
        const [momentsResponse, occasionsResponse] = await Promise.all([
          apiClient.getMoments(),
          apiClient.getOccasions()
        ]);
        if (!ignore) {
          setMoments(momentsResponse.data.moments);
          setOccasions(occasionsResponse.data.occasions ?? []);
          setStatus({ isLoading: false, error: '' });
        }
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    load();
    return () => {
      ignore = true;
    };
  }, []);

  const occasionMap = useMemo(
    () =>
      Object.fromEntries(
        occasions.map((occasion) => [toOccasionToken(occasion.slug || occasion.name || occasion.id), occasion])
      ),
    [occasions]
  );

  const activeMoments = useMemo(
    () => moments.filter((moment) => moment.status !== 'paused'),
    [moments]
  );
  const pausedMoments = useMemo(
    () => moments.filter((moment) => moment.status === 'paused'),
    [moments]
  );
  const visibleMoments = useMemo(() => {
    if (filter === 'active') {
      return activeMoments;
    }
    if (filter === 'paused') {
      return pausedMoments;
    }
    return [...activeMoments, ...pausedMoments];
  }, [activeMoments, filter, pausedMoments]);

  const remixSummary = useMemo(
    () => (remixState.draft ? summarizeDraft(remixState.draft) : null),
    [remixState.draft]
  );

  useEffect(() => {
    if (!remixSummary?.hasChanges) {
      return undefined;
    }

    function handleBeforeUnload(event) {
      event.preventDefault();
      event.returnValue = '';
    }

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [remixSummary?.hasChanges]);

  async function handlePause(momentId) {
    if (!window.confirm('Pause this Moment? It will move below your active plans and keep all saved products intact.')) {
      return;
    }
    const response = await apiClient.updateMomentStatus(momentId, { status: 'paused' });
    setMoments((current) =>
      current.map((moment) => (moment.id === momentId ? response.data.moment : moment))
    );
    showToast('Your Moment is now on pause.', 'success');
  }

  async function handleRename(moment) {
    const nextName = window.prompt('Rename this moment', moment.name);
    if (!nextName || nextName === moment.name) {
      return;
    }
    const response = await apiClient.renameMoment(moment.id, { name: nextName });
    setMoments((current) =>
      current.map((item) => (item.id === moment.id ? response.data.moment : item))
    );
    showToast('Moment renamed.', 'success');
  }

  async function handleBringItBack(momentId) {
    const response = await apiClient.updateMomentStatus(momentId, { status: 'active' });
    setMoments((current) =>
      current.map((moment) => (moment.id === momentId ? response.data.moment : moment))
    );
    showToast('Your Moment is back in action.', 'success');
  }

  async function openRemix(momentId) {
    setRemixState((current) => ({
      ...current,
      isOpen: true,
      isLoading: true,
      error: '',
      alternatives: [],
      alternativesFor: null
    }));
    try {
      const response = await apiClient.remixMoment(momentId);
      setRemixState({
        isOpen: true,
        isLoading: false,
        error: '',
        draft: buildDraftFromRemix(response.data),
        moment: response.data.moment,
        alternativesFor: null,
        alternatives: [],
        alternativesLoading: false
      });
    } catch (requestError) {
      setRemixState((current) => ({
        ...current,
        isOpen: true,
        isLoading: false,
        error: requestError.message
      }));
    }
  }

  function closeRemix() {
    if (remixSummary?.hasChanges && !window.confirm('Discard your unsaved remix changes?')) {
      return;
    }
    setRemixState({
      isOpen: false,
      isLoading: false,
      error: '',
      draft: null,
      moment: null,
      alternativesFor: null,
      alternatives: [],
      alternativesLoading: false
    });
  }

  function updateDraftItem(slotId, updater) {
    setRemixState((current) => ({
      ...current,
      draft: {
        ...current.draft,
        items: current.draft.items.map((item) =>
          item.slotId === slotId ? updater(item) : item
        )
      }
    }));
  }

  function handleDrop(slotId) {
    updateDraftItem(slotId, (item) => ({
      ...item,
      removed: !item.removed,
      changed: !item.removed || item.switched
    }));
  }

  async function openAlternatives(item) {
    if (!remixState.moment) {
      return;
    }
    setRemixState((current) => ({
      ...current,
      alternativesFor: item.slotId,
      alternativesLoading: true,
      alternatives: []
    }));
    const response = await apiClient.getRemixAlternatives(remixState.moment.id, item.sourceProductId, {
      categoryScope: 'same-category'
    });
    setRemixState((current) => ({
      ...current,
      alternativesFor: item.slotId,
      alternativesLoading: false,
      alternatives: response.data.alternatives
    }));
  }

  function applyAlternative(slotId, alternative) {
    updateDraftItem(slotId, (item) => ({
      ...item,
      removed: false,
      switched: true,
      changed: true,
      replacementProductId: alternative.productId,
      replacementSku: alternative.selectedSku,
      image: alternative.image,
      productName: alternative.productName,
      brand: alternative.brand,
      category: alternative.category,
      currentColour: alternative.colour,
      size: alternative.size,
      currentPrice: alternative.discountedPrice,
      originalPrice: alternative.originalPrice,
      estimatedDeliveryDate: alternative.estimatedDeliveryDate,
      deliveryStatus: alternative.deliveryStatus,
      stockState: 'Available'
    }));
    setRemixState((current) => ({
      ...current,
      alternativesFor: null,
      alternatives: []
    }));
  }

  function undoSwitch(slotId, original) {
    updateDraftItem(slotId, (item) => ({
      ...original,
      slotId: original.slotId,
      sourceProductId: original.sourceProductId,
      role: original.role,
      category: original.category,
      currentColour: original.currentColour,
      availableColours: original.availableColours,
      required: original.required,
      image: original.image,
      productName: original.productName,
      brand: original.brand,
      size: original.size,
      savedPrice: original.savedPrice,
      currentPrice: original.savedPrice,
      originalPrice: original.originalPrice,
      estimatedDeliveryDate: original.estimatedDeliveryDate,
      deliveryStatus: original.deliveryStatus,
      stockState: original.stockState,
      removed: false,
      changed: false,
      switched: false,
      replacementProductId: null,
      replacementSku: null
    }));
    setRemixState((current) => ({
      ...current,
      alternativesFor: current.alternativesFor === slotId ? null : current.alternativesFor,
      alternatives: current.alternativesFor === slotId ? [] : current.alternatives
    }));
  }

  async function saveRemix() {
    if (!remixState.moment || !remixState.draft || !remixSummary) {
      return;
    }
    if (!remixSummary.isComplete) {
      showToast(`Your look needs a ${remixSummary.missingRoles[0]} before it can be saved.`, 'error');
      return;
    }
    if (!remixSummary.hasChanges) {
      return;
    }
    const confirmed = window.confirm(`Save this remix to ${remixState.draft.momentName}?`);
    if (!confirmed) {
      return;
    }
    const itemUpdates = remixState.draft.items.map((item) => ({
      slotId: item.slotId,
      action: item.removed ? 'remove' : item.switched ? 'replace' : 'keep',
      replacementProductId: item.replacementProductId,
      replacementSku: item.replacementSku
    }));
    const response = await apiClient.saveMomentRemix(remixState.moment.id, {
      confirmSave: true,
      itemUpdates
    });
    setMoments((current) =>
      current.map((moment) => (moment.id === remixState.moment.id ? response.data.moment : moment))
    );
    showToast('Saved combination updated.', 'success');
    closeRemix();
  }

  if (status.isLoading) {
    return (
      <StatusView
        title="Loading saved moments"
        message="Fetching your stored outfit selections."
      />
    );
  }

  if (status.error) {
    return (
      <StatusView
        title="Saved moments unavailable"
        message={status.error}
        tone="error"
      />
    );
  }

  if (!moments.length) {
    return (
      <StatusView
        title="No saved moments yet"
        message="Save a recommendation you explicitly accept to see it here."
        actionLabel="Start a Moment"
        actionHref="/moments/builder"
      />
    );
  }

  return (
    <section className="stack">
      <div className="page-heading split-heading">
        <div>
          <p className="eyebrow">Saved Moments</p>
          <h2>Your verified recommendation picks, saved with snapshots.</h2>
        </div>
        <div className="inline-actions wrap-actions" aria-label="Saved moment filters">
          {[
            ['all', 'All'],
            ['active', 'Active'],
            ['paused', 'On Pause']
          ].map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={`ghost-button compact-button${filter === value ? ' active' : ''}`}
              onClick={() => setFilter(value)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="card-grid address-grid">
        {visibleMoments.map((moment) => {
          const expanded = expandedId === moment.id;
          const paused = moment.status === 'paused';
          const occasion = occasionMap[toOccasionToken(moment.occasion)];
          return (
            <article
              key={moment.id}
              className={`feature-card saved-moment-card${paused ? ' saved-moment-paused' : ''}`}
              style={cardTheme(moment, occasionMap)}
            >
              <div className="saved-moment-card__overlay" />
              <div className="saved-moment-card__content">
                <div className="split-heading compact-split">
                  <p className="eyebrow">{moment.occasion}</p>
                  {paused ? <span className="status-chip saved-moment-status">On Pause</span> : null}
                </div>
                <div className="saved-moment-card__hero">
                  <SavedMomentPreview
                    moment={moment}
                    occasion={occasion}
                    profileGender={user?.gender}
                    paused={paused}
                  />
                  <div className="saved-moment-card__copy">
                    <h3>{moment.name}</h3>
                    <p>
                      Saved on {formatDate(moment.createdAt)} for {formatDate(moment.requiredDate)}
                    </p>
                    <p>Total: {formatMoney(moment.selectedCombination.totalPriceAtSelection)}</p>
                    <p>
                      Delivery:{' '}
                      {deliveryLabel(moment.selectedCombination.deliveryEstimateSnapshot.deliveryStatus)}
                    </p>
                  </div>
                </div>
                <div className="inline-actions wrap-actions">
                  <button
                    type="button"
                    className="ghost-button compact-button"
                    onClick={() => setExpandedId(expanded ? null : moment.id)}
                  >
                    {expanded ? 'Hide Details' : 'View Details'}
                  </button>
                  {!paused ? (
                    <>
                      <button
                        type="button"
                        className="ghost-button compact-button"
                        onClick={() => handleRename(moment)}
                      >
                        Rename
                      </button>
                      <button
                        type="button"
                        className="ghost-button compact-button"
                        onClick={() => openRemix(moment.id)}
                      >
                        Remix Look
                      </button>
                      <button
                        type="button"
                        className="primary-button compact-button"
                        onClick={() => handlePause(moment.id)}
                      >
                        Pause Plan
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      className="primary-button compact-button"
                      onClick={() => handleBringItBack(moment.id)}
                    >
                      Bring It Back
                    </button>
                  )}
                </div>

                {expanded ? (
                  <div className="saved-moment-details">
                    <div className="detail-grid">
                      <div>
                        <dt>Required date</dt>
                        <dd>{formatDate(moment.requiredDate)}</dd>
                      </div>
                      <div>
                        <dt>Saved date</dt>
                        <dd>{formatDate(moment.createdAt)}</dd>
                      </div>
                      <div>
                        <dt>Total</dt>
                        <dd>{formatMoney(moment.selectedCombination.totalPriceAtSelection)}</dd>
                      </div>
                      <div>
                        <dt>Delivery</dt>
                        <dd>{deliveryLabel(moment.selectedCombination.deliveryEstimateSnapshot.deliveryStatus)}</dd>
                      </div>
                    </div>
                    <div className="builder-selected-list">
                      {moment.selectedCombination.selectedProducts.map((product) => (
                        <article key={product.selectedSku} className="mini-card builder-selected-item saved-product-card">
                          <ImageWithFallback
                            src={productImage(product)}
                            alt={product.productName}
                            className="builder-selected-image"
                            placeholderLabel={product.productName?.[0] ?? 'P'}
                          />
                          <div className="card-copy">
                            <p className="eyebrow saved-product-meta">{product.brand}</p>
                            <h3>{product.productName}</h3>
                            <p className="saved-product-meta">{product.category} · {product.colour} · {product.size}</p>
                            <p className="saved-product-meta">Saved at {formatMoney(product.priceAtSelection)}</p>
                            <p className="saved-product-meta">Original {formatMoney(product.originalPriceAtSelection)}</p>
                            <p className="saved-product-meta">Delivery {deliveryLabel(product.deliveryStatus)}</p>
                            <p className="saved-product-meta">Arrives {formatDate(product.estimatedDeliveryDate)}</p>
                          </div>
                        </article>
                      ))}
                    </div>
                  </div>
                ) : null}
              </div>
            </article>
          );
        })}
      </div>

      {remixState.isOpen ? (
        <section className="saved-remix-shell" aria-label="Remix Look editor">
          <div className="saved-remix-dialog feature-card">
            {remixState.isLoading ? (
              <StatusView title="Loading remix draft" message="Preparing your saved combination for editing." />
            ) : remixState.error ? (
              <StatusView title="Remix unavailable" message={remixState.error} tone="error" />
            ) : remixState.draft && remixSummary ? (
              <>
                <div className="split-heading">
                  <div>
                    <p className="eyebrow">Remix Look</p>
                    <h2>{remixState.draft.momentName}</h2>
                    <p>Edit the saved products below. The original combination stays unchanged until you save.</p>
                  </div>
                  <div className="inline-actions wrap-actions">
                    <button type="button" className="ghost-button compact-button" onClick={closeRemix}>
                      Cancel
                    </button>
                    <button
                      type="button"
                      className="primary-button compact-button"
                      onClick={saveRemix}
                      disabled={!remixSummary.hasChanges || !remixSummary.isComplete}
                    >
                      Save Remix
                    </button>
                  </div>
                </div>

                <div className="saved-remix-summary">
                  <div className="mini-card">
                    <strong>{formatMoney(remixSummary.total)}</strong>
                    <span>New total</span>
                  </div>
                  <div className="mini-card">
                    <strong>{formatMoney(remixSummary.total - remixState.draft.previousTotal)}</strong>
                    <span>Price difference</span>
                  </div>
                  <div className="mini-card">
                    <strong>{deliveryLabel(remixSummary.deliveryStatus)}</strong>
                    <span>Delivery status</span>
                  </div>
                  <div className="mini-card">
                    <strong>{remixSummary.latestArrival ? formatDate(remixSummary.latestArrival) : 'Unknown'}</strong>
                    <span>Latest arrival</span>
                  </div>
                </div>

                {!remixSummary.isComplete ? (
                  <p className="builder-restore-note">
                    Your look needs a {remixSummary.missingRoles[0]} before it can be saved.
                  </p>
                ) : null}

                <div className="saved-remix-grid">
                  <div className="saved-remix-items">
                    {remixState.draft.items.map((item) => {
                      return (
                        <article key={item.slotId} className={`mini-card saved-remix-item${item.removed ? ' saved-remix-item-removed' : ''}`}>
                          <ImageWithFallback
                            src={productImage(item)}
                            alt={item.productName}
                            className="saved-remix-image"
                            placeholderLabel={item.productName?.[0] ?? 'P'}
                          />
                          <div className="card-copy">
                            <p className="eyebrow">{item.brand}</p>
                            <h3>{item.productName}</h3>
                            <p>{item.role} · {item.currentColour} · {item.size}</p>
                            <p>Current price {formatMoney(item.currentPrice || item.savedPrice)}</p>
                            <p>Delivery {deliveryLabel(item.deliveryStatus)}</p>
                            {item.switched ? <span className="status-chip">Switched</span> : null}
                            {item.required ? <span className="status-chip">Required</span> : null}
                          </div>
                          <div className="inline-actions wrap-actions">
                            <button
                              type="button"
                              className="ghost-button compact-button"
                              onClick={() => handleDrop(item.slotId)}
                            >
                              {item.removed ? 'Undo Drop' : 'Drop This'}
                            </button>
                            <button
                              type="button"
                              className="ghost-button compact-button"
                              onClick={() => openAlternatives(item)}
                            >
                              Switch It Up
                            </button>
                            {item.switched ? (
                              <button
                                type="button"
                                className="ghost-button compact-button"
                                onClick={() => undoSwitch(item.slotId, item.sourceSnapshot)}
                              >
                                Undo Switch
                              </button>
                            ) : null}
                          </div>
                        </article>
                      );
                    })}
                  </div>

                  <aside className="saved-remix-alternatives">
                    <div className="page-heading">
                      <p className="eyebrow">Switch It Up</p>
                      <h3>Compatible replacements</h3>
                    </div>
                    {remixState.alternativesLoading ? (
                      <p>Loading alternatives…</p>
                    ) : remixState.alternativesFor ? (
                      remixState.alternatives.length ? (
                        <div className="builder-selected-list">
                          {remixState.alternatives.map((alternative) => (
                            <article key={`${alternative.productId}-${alternative.selectedSku}`} className="mini-card saved-product-card">
                              <ImageWithFallback
                                src={productImage(alternative)}
                                alt={alternative.productName}
                                className="builder-selected-image"
                                placeholderLabel={alternative.productName[0]}
                              />
                              <div className="card-copy">
                                <p className="eyebrow">{alternative.brand}</p>
                                <h3>{alternative.productName}</h3>
                                <p>{alternative.category} · {alternative.colour} · {alternative.size}</p>
                                <p>{formatMoney(alternative.discountedPrice)}</p>
                                <p>Rating {alternative.averageRating}</p>
                                <p>Arrives {formatDate(alternative.estimatedDeliveryDate)}</p>
                                <p>Delta {formatMoney(alternative.deltaFromCurrent)}</p>
                              </div>
                              <button
                                type="button"
                                className="primary-button compact-button"
                                onClick={() => applyAlternative(remixState.alternativesFor, alternative)}
                              >
                                Select Replacement
                              </button>
                            </article>
                          ))}
                        </div>
                      ) : (
                        <p>No compatible replacements are available right now.</p>
                      )
                    ) : (
                      <p>Select Switch It Up on a saved product to see same-role alternatives.</p>
                    )}
                  </aside>
                </div>
              </>
            ) : null}
          </div>
        </section>
      ) : null}
    </section>
  );
}
