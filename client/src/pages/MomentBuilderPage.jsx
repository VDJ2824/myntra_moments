import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { apiClient } from '../api/client';
import ImageWithFallback from '../components/ImageWithFallback';
import ProductImage from '../components/ProductImage';
import StatusView from '../components/StatusView';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/ToastProvider';
import {
  BUDGET_OPTIONS,
  COLOUR_SWATCHES,
  NO_ACCESSORY_OPTION,
  NO_PREFERENCE_COLOUR,
  SIZE_OPTIONS,
  TODAY_ISO,
  accessoryOptionsFromOccasion,
  buildGeneratePayload,
  clearDraftFromStorage,
  displayAccessory,
  getDefaultWizardState,
  loadDraftFromStorage,
  mergeUnique,
  resolveDeliveryAddressId,
  saveDraftToStorage,
  selectBudgetOption,
  themeFromOccasion,
  toggleAccessory,
  toggleAvoidedColour,
  togglePreferredColour,
  validateStep
} from '../moment-builder/utils';
import { getOccasionCover } from '../moment-builder/occasionCover';
import { dedupeOccasions } from '../moment-builder/displayOccasions';

const STEP_TITLES = [
  'Choose your moment',
  'Set total budget',
  'Choose colours',
  'Choose accessories',
  'Size and delivery'
];

const DELIVERY_STATUS_COPY = {
  ARRIVES_ON_TIME: 'Arrives on time',
  DELIVERY_RISK: 'Arrives on your required date',
  CANNOT_ARRIVE_ON_TIME: 'Cannot arrive on time',
  DELIVERY_UNKNOWN: 'Delivery timing unavailable'
};

const GENERATION_STAGES = [
  'Checking your selections',
  'Finding stocked catalogue pieces',
  'Building outfit combinations',
  'Ranking with Gemini when available',
  'Preparing your result'
];

const FALLBACK_OCCASIONS = [
  {
    id: 'occasion-wedding',
    name: 'Wedding',
    slug: 'wedding',
    description: 'Statement pieces for celebrations, ceremonies, and long event days.',
    gradientStart: '#8E2DE2',
    gradientEnd: '#E94057',
    accentColour: '#FFD1DC',
    heroImage: '/images/register/festive-pulse.png',
    suggestedAccessoryTypes: ['Jewellery', 'Handbag'],
    styleKeywords: ['Elegant', 'Glamorous', 'Traditional']
  },
  {
    id: 'occasion-fest',
    name: 'College Fest',
    slug: 'fest',
    description: 'Campus-ready looks with confident colour, movement, and playful polish.',
    gradientStart: '#FF6B6B',
    gradientEnd: '#A044FF',
    accentColour: '#FFE3F1',
    heroImage: '/images/register/festive-pulse.png',
    suggestedAccessoryTypes: ['Purses', 'Chains', 'Earrings', 'Sandals', 'Casual Shoes', 'Sunglasses'],
    styleKeywords: ['Traditional', 'Trendy', 'Glamorous']
  },
  {
    id: 'occasion-interview',
    name: 'Interview',
    slug: 'interview',
    description: 'Confident, clean combinations that stay sharp through the day.',
    gradientStart: '#4B79A1',
    gradientEnd: '#283E51',
    accentColour: '#D9E9F7',
    heroImage: '/images/register/sunset-soiree.png',
    suggestedAccessoryTypes: ['Watch', 'Footwear'],
    styleKeywords: ['Formal', 'Minimal', 'Elegant']
  },
  {
    id: 'occasion-vacation',
    name: 'Vacation',
    slug: 'vacation',
    description: 'Easy, breathable styling for travel days, brunches, and sunsets.',
    gradientStart: '#FFB347',
    gradientEnd: '#FF6F61',
    accentColour: '#FFF0D9',
    heroImage: '/images/register/weekend-escape.png',
    suggestedAccessoryTypes: ['Sandals', 'Casual Shoes', 'Sunglasses', 'Trolley Bags'],
    styleKeywords: ['Comfortable', 'Relaxed', 'Trendy']
  },
  {
    id: 'occasion-date-night',
    name: 'Date Night',
    slug: 'date-night',
    description: 'Dressed-up evening looks with texture, confidence, and glow.',
    gradientStart: '#C31432',
    gradientEnd: '#240B36',
    accentColour: '#F7D5E1',
    heroImage: '/images/register/sunset-soiree.png',
    suggestedAccessoryTypes: ['Heels', 'Purses', 'Necklaces', 'Earrings', 'Casual Shoes', 'Watches', 'Chains'],
    styleKeywords: ['Elegant', 'Glamorous', 'Minimal']
  },
  {
    id: 'occasion-casual',
    name: 'Casual',
    slug: 'casual',
    description: 'Balanced everyday looks for shopping plans, cafe hops, and quick outings.',
    gradientStart: '#FF9966',
    gradientEnd: '#FF5E62',
    accentColour: '#FFE4D8',
    heroImage: '/images/register/weekend-escape.png',
    suggestedAccessoryTypes: ['Sneakers', 'Handbags', 'Watches', 'Backpacks'],
    styleKeywords: ['Comfortable', 'Relaxed', 'Trendy']
  }
];

function normalizeWizardDraft(draft, availableOccasions) {
  if (!draft) {
    return null;
  }

  const normalizedOccasionName = draft.occasionName?.trim().toLowerCase().replace(/\s+/g, ' ');
  const resolvedOccasion = availableOccasions.find((occasion) => {
    const normalizedName = occasion.name.trim().toLowerCase().replace(/\s+/g, ' ');
    return (
      occasion.id === draft.occasionId ||
      occasion.slug === draft.occasionSlug ||
      occasion.name === draft.occasionName ||
      normalizedName === normalizedOccasionName
    );
  });

  return {
    ...draft,
    occasionId: resolvedOccasion?.id ?? draft.occasionId ?? '',
    occasionSlug: resolvedOccasion?.slug ?? draft.occasionSlug ?? '',
    occasionName: resolvedOccasion?.name ?? draft.occasionName ?? ''
  };
}

function StepProgress({ step }) {
  return (
    <ol className="builder-progress" aria-label="Moment Builder progress">
      {STEP_TITLES.map((title, index) => {
        const item = index + 1;
        const tone = item < step ? 'done' : item === step ? 'current' : 'upcoming';
        return (
          <li key={title} className={`progress-chip ${tone}`} aria-current={item === step ? 'step' : undefined}>
            <span>{item}</span>
            <small>{title}</small>
          </li>
        );
      })}
    </ol>
  );
}

function formatCurrency(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0
  }).format(Number(value ?? 0));
}

function formatDateLabel(value) {
  if (!value) {
    return 'Awaiting route confirmation';
  }

  const parsed = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  }).format(parsed);
}

function formatScore(value) {
  return Math.max(0, Math.min(100, Math.round(Number(value ?? 0))));
}

function formatDiscount(product) {
  const original = Number(product.originalPrice ?? 0);
  const discounted = Number(product.discountedPrice ?? 0);
  if (!original || discounted >= original) {
    return null;
  }
  return `${Math.round(((original - discounted) / original) * 100)}% off`;
}

function scoringModeLabel(mode) {
  return mode === 'ai_enhanced' ? 'AI-enhanced styling' : 'Smart rule-based match';
}

function scoreBreakdownRows(combination) {
  const breakdown = combination.scoreBreakdown ?? {};
  return [
    ['Occasion suitability', breakdown.occasion ?? breakdown.occasionMatch],
    ['Colour harmony', breakdown.colour ?? breakdown.colourMatch],
    ['Accessory fit', breakdown.accessories ?? breakdown.accessoryCompleteness],
    ['Delivery confidence', breakdown.delivery ?? breakdown.deliverySuitability],
    ['Ratings signal', breakdown.ratings ?? breakdown.rating],
    ['Budget fit', breakdown.budget ?? breakdown.budgetUtilisation],
    ['Style direction', breakdown.style]
  ].filter(([, value]) => value !== undefined && value !== null);
}

function shouldShowSize(product) {
  const size = String(product.size ?? '').trim().toLowerCase();
  return size && size !== 'one size';
}

function formatAddressLabel(address) {
  if (!address) {
    return 'Selected delivery address';
  }

  return [address.label, address.city, address.state].filter(Boolean).join(' · ');
}

function buildRemixState(remixPrefill) {
  if (!remixPrefill?.moment || !remixPrefill?.remixItems?.length) {
    return null;
  }

  return {
    sourceMomentId: remixPrefill.moment.id,
    sourceCombinationId: remixPrefill.moment.selectedCombination.combinationId,
    itemEdits: remixPrefill.remixItems.map((item) => ({
      sourceProductId: item.sourceProductId,
      role: item.role,
      category: item.category,
      currentColour: item.currentColour,
      availableColours: item.availableColours ?? [],
      action: 'keep',
      preferredColour: NO_PREFERENCE_COLOUR
    }))
  };
}

function OccasionCard({ occasion, active, onSelect, profileGender }) {
  return (
    <button
      type="button"
      className={`builder-option-card builder-occasion-card moment-card${active ? ' active' : ''}`}
      onClick={onSelect}
      aria-pressed={active}
      aria-label={`Choose ${occasion.name}`}
      style={{
        '--option-start': occasion.gradientStart,
        '--option-end': occasion.gradientEnd,
        '--option-accent': occasion.accentColour
      }}
    >
      <div className="builder-occasion-image-wrap moment-card__image-wrap">
        <ImageWithFallback
          src={getOccasionCover(occasion, profileGender, 'card')}
          alt={occasion.name}
          className="builder-occasion-image moment-card__image"
          placeholderLabel={occasion.name[0]}
        />
        <span className="builder-occasion-check" aria-hidden="true">{active ? '✓' : ''}</span>
      </div>
      <div className="builder-card-copy moment-card__content">
        <div className="builder-card-heading">
          <strong>{occasion.name}</strong>
          <span
            className="moment-card__description"
            title={occasion.description}
            aria-label={occasion.description}
          >
            {occasion.description}
          </span>
        </div>
      </div>
    </button>
  );
}

function SummaryRow({ label, value, onEdit }) {
  return (
    <article className="builder-summary-row">
      <div>
        <p className="eyebrow">{label}</p>
        <strong>{value}</strong>
      </div>
      <button type="button" className="ghost-button compact-button" onClick={onEdit}>
        Edit
      </button>
    </article>
  );
}

function RecommendationResult({
  recommendation,
  deliveryAddress,
  savedCombinationIds,
  wishlistedCombinationIds,
  onSaveCombination,
  onToggleWishlist,
  onWishlistProduct,
  onClearResults
}) {
  const combinations = recommendation.combinations ?? [];
  const addressLabel = formatAddressLabel(deliveryAddress);
  const stageEntries = Object.entries(recommendation.stageCounts ?? {});
  const profileSuggestion = recommendation.noResultSuggestions?.find(
    (suggestion) => suggestion.action === 'CHANGE_PROFILE'
  );

  if (!combinations.length) {
    return (
      <section className="stack">
        <article className="feature-card builder-result-card">
          <p className="eyebrow">No valid combinations yet</p>
          <h2>{recommendation.title}</h2>
          <p>{recommendation.summary}</p>
          <div className="builder-result-meta">
            <span className="status-chip">Delivery address: {addressLabel}</span>
            {recommendation.reasonCode ? (
              <span className="status-chip">Reason: {recommendation.reasonCode.replaceAll('_', ' ')}</span>
            ) : null}
            <span className="status-chip">Generated {formatDateLabel(recommendation.generatedAt?.slice(0, 10))}</span>
          </div>
          {stageEntries.length ? (
            <div className="builder-stage-grid" aria-label="Generation stage counts">
              {stageEntries.map(([label, value]) => (
                <span key={label} className="status-chip">
                  {label.replace(/([A-Z])/g, ' $1').trim()}: {value}
                </span>
              ))}
            </div>
          ) : null}
          {recommendation.noResultSuggestions?.length ? (
            <div className="builder-suggestion-list">
              {recommendation.noResultSuggestions.map((suggestion) => (
                <article key={`${suggestion.type}-${suggestion.message}`} className="mini-card builder-suggestion-card">
                  <strong>{suggestion.label ?? suggestion.type}</strong>
                  <p>{suggestion.message}</p>
                  {suggestion.evidence ? <p className="subtle-copy">{suggestion.evidence}</p> : null}
                </article>
              ))}
            </div>
          ) : null}
          {recommendation.warnings?.length ? (
            <div className="builder-notes error-list">
              {recommendation.warnings.map((warning) => (
                <p key={warning}>{warning}</p>
              ))}
            </div>
          ) : null}
          <div className="inline-actions wrap-actions">
            {profileSuggestion ? (
              <Link className="primary-button compact-button button-link" to="/profile">
                Go to Profile
              </Link>
            ) : null}
            <button type="button" className="ghost-button compact-button" onClick={onClearResults}>
              Adjust preferences
            </button>
          </div>
        </article>
      </section>
    );
  }

  return (
    <section className="stack">
      <article className="feature-card builder-result-card">
        <p className="eyebrow">Generated moment</p>
        <h2>{recommendation.title}</h2>
        <p>{recommendation.summary}</p>
        <div className="builder-result-meta">
          <span className="status-chip">
            {recommendation.returnedCount ?? combinations.length} of {recommendation.requestedCount ?? combinations.length} combinations returned
          </span>
          <span className="status-chip">Delivery address: {addressLabel}</span>
          <span className="status-chip">Catalogue-backed ranking</span>
        </div>
        {recommendation.limitedReason ? (
          <p className="subtle-copy">{recommendation.limitedReason.message}</p>
        ) : null}
        {recommendation.styleBrief ? (
          <article className="mini-card builder-suggestion-card">
            <strong>{recommendation.styleBrief.headline}</strong>
            <p>{recommendation.styleBrief.aesthetic}</p>
            <p className="subtle-copy">{recommendation.styleBrief.paletteNote}</p>
          </article>
        ) : null}
        {recommendation.warnings?.length ? (
          <div className="builder-notes error-list">
            {recommendation.warnings.map((warning) => (
              <p key={warning}>{warning}</p>
            ))}
          </div>
        ) : null}
      </article>

      <div className="builder-comparison-grid">
        {combinations.map((combination) => {
          const isSaved = savedCombinationIds.includes(combination.combinationId);
          const isWishlisted = wishlistedCombinationIds.includes(combination.combinationId);

          return (
            <article key={combination.combinationId} className="feature-card builder-combination-card">
              <div className="split-heading compact-split builder-combination-header">
                <div>
                  <p className="eyebrow">{combination.resultLabel}</p>
                  <h3>{formatScore(combination.finalScore)}% match</h3>
                  <div className="builder-badge-row" aria-label="Match badges">
                    {(combination.badges?.length ? combination.badges : [scoringModeLabel(combination.scoringMode)]).map((badge) => (
                      <span key={badge} className="status-chip">{badge}</span>
                    ))}
                    <span className="status-chip">{scoringModeLabel(combination.scoringMode)}</span>
                  </div>
                </div>
                <span className={`status-chip delivery-${combination.deliveryStatus.toLowerCase()}`}>
                  {DELIVERY_STATUS_COPY[combination.deliveryStatus]}
                </span>
              </div>

              <div className="detail-grid builder-combination-stats">
                <div>
                  <dt>Final total</dt>
                  <dd>{formatCurrency(combination.finalTotal)}</dd>
                </div>
                <div>
                  <dt>Remaining budget</dt>
                  <dd>{formatCurrency(combination.amountRemaining)}</dd>
                </div>
                <div>
                  <dt>Catalogue value</dt>
                  <dd>
                    {Number(combination.originalTotal) > Number(combination.finalTotal)
                      ? `${formatCurrency(Number(combination.originalTotal) - Number(combination.finalTotal))} saved`
                      : 'Fair price'}
                  </dd>
                </div>
                <div>
                  <dt>Estimated arrival</dt>
                  <dd>{formatDateLabel(combination.overallEstimatedArrival)}</dd>
                </div>
              </div>

              <p className="builder-explanation">{combination.matchExplanation}</p>
              <p className="subtle-copy"><strong>Styling tip:</strong> {combination.stylingTip}</p>

              {combination.matchReasons?.length ? (
                <ul className="builder-reason-list">
                  {combination.matchReasons.slice(0, 3).map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              ) : null}

              <details className="score-details">
                <summary>Why this match?</summary>
                <div className="score-breakdown-grid">
                  {scoreBreakdownRows(combination).map(([label, value]) => (
                    <div key={label} className="score-row">
                      <span>{label}</span>
                      <strong>{formatScore(value)}%</strong>
                      <div className="score-track" aria-hidden="true">
                        <span style={{ width: `${formatScore(value)}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </details>

              <div className="builder-selected-list">
                {combination.selectedProducts.map((product) => (
                  <article key={product.selectedSku} className="mini-card builder-selected-item">
                    <ProductImage
                      image={product.image}
                      category={product.category}
                      productName={product.productName}
                      variantColour={product.colour}
                      className="builder-selected-image"
                    />
                    <div className="card-copy">
                      <p className="eyebrow">{product.brand}</p>
                      <h3>{product.productName}</h3>
                      <p>{[product.category, product.colour, shouldShowSize(product) ? `Size ${product.size}` : null].filter(Boolean).join(' · ')}</p>
                      <p className="subtle-copy">Arrives by {formatDateLabel(product.estimatedDeliveryDate)}</p>
                      <div className="price-row">
                        <strong>{formatCurrency(product.discountedPrice)}</strong>
                        {Number(product.originalPrice) > Number(product.discountedPrice) ? (
                          <span>{formatCurrency(product.originalPrice)}</span>
                        ) : null}
                        {formatDiscount(product) ? <small className="discount-badge">{formatDiscount(product)}</small> : null}
                      </div>
                      <button
                        type="button"
                        className="ghost-button compact-button product-wishlist-button"
                        onClick={() => onWishlistProduct(product.productId)}
                      >
                        Wishlist piece
                      </button>
                    </div>
                  </article>
                ))}
              </div>

              <div className="inline-actions wrap-actions">
                <button
                  type="button"
                  className="ghost-button compact-button"
                  onClick={() => onSaveCombination(combination)}
                >
                  {isSaved ? 'Saved locally' : 'Save combination'}
                </button>
                <button
                  type="button"
                  className="primary-button compact-button"
                  onClick={() => onToggleWishlist(combination.combinationId)}
                >
                  {isWishlisted ? 'Wishlisted' : 'Wishlist these pieces'}
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

export default function MomentBuilderPage() {
  const { user } = useAuth();
  const location = useLocation();
  const { showToast } = useToast();
  const [occasions, setOccasions] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });
  const [step, setStep] = useState(1);
  const [wizard, setWizard] = useState(() => getDefaultWizardState(user));
  const [errors, setErrors] = useState({});
  const [restored, setRestored] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationStageIndex, setGenerationStageIndex] = useState(0);
  const [recommendation, setRecommendation] = useState(null);
  const [savedCombinationIds, setSavedCombinationIds] = useState([]);
  const [wishlistedCombinationIds, setWishlistedCombinationIds] = useState([]);
  const resultRef = useRef(null);

  const addresses = useMemo(() => user?.addresses ?? [], [user?.addresses]);

  useEffect(() => {
    let ignore = false;

    async function loadOccasions() {
      try {
        const response = await apiClient.getOccasions();
        if (ignore) {
          return;
        }

        const nextOccasions = dedupeOccasions(
          response.data.occasions?.length ? response.data.occasions : FALLBACK_OCCASIONS
        );
        setOccasions(nextOccasions);
        const storedDraft = loadDraftFromStorage();
        const defaults = getDefaultWizardState(user);
        if (storedDraft) {
          setWizard({ ...defaults, ...normalizeWizardDraft(storedDraft, nextOccasions) });
          setRestored(true);
        } else {
          setWizard(defaults);
        }
        setStatus({ isLoading: false, error: '' });
      } catch (requestError) {
        if (!ignore) {
          const defaults = getDefaultWizardState(user);
          const storedDraft = loadDraftFromStorage();
          setOccasions(dedupeOccasions(FALLBACK_OCCASIONS));
          setWizard(
            storedDraft
              ? { ...defaults, ...normalizeWizardDraft(storedDraft, FALLBACK_OCCASIONS) }
              : defaults
          );
          setRestored(Boolean(storedDraft));
          setStatus({ isLoading: false, error: '' });
          showToast('Using built-in moment cards while the occasion catalogue catches up.', 'info');
        }
      }
    }

    loadOccasions();

    return () => {
      ignore = true;
    };
  }, [showToast, user]);

  useEffect(() => {
    if (!status.isLoading && !recommendation) {
      saveDraftToStorage(wizard);
    }
  }, [wizard, status.isLoading, recommendation]);

  useEffect(() => {
    if (!isGenerating) {
      setGenerationStageIndex(0);
      return undefined;
    }

    const timerId = window.setInterval(() => {
      setGenerationStageIndex((current) => Math.min(current + 1, GENERATION_STAGES.length - 1));
    }, 700);
    return () => window.clearInterval(timerId);
  }, [isGenerating]);

  useEffect(() => {
    if (recommendation && typeof resultRef.current?.scrollIntoView === 'function') {
      resultRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [recommendation]);

  useEffect(() => {
    if (status.isLoading || !addresses.length) {
      return;
    }

    const deliveryAddressId = resolveDeliveryAddressId(wizard, addresses, user);
    if (deliveryAddressId && deliveryAddressId !== wizard.deliveryAddressId) {
      setWizard((current) => ({ ...current, deliveryAddressId }));
    }
  }, [addresses, status.isLoading, user, wizard]);

  useEffect(() => {
    const recreatedMoment = location.state?.recreatedMoment;
    const wishlistPrefill = location.state?.wishlistPrefill;
    const selectedOccasionFromState = location.state?.selectedOccasion;
    const remixPrefill = location.state?.remixPrefill;

    if (recreatedMoment) {
      setRecommendation(recreatedMoment);
    }

    if (selectedOccasionFromState) {
      setWizard((current) => ({
        ...current,
        occasionId: selectedOccasionFromState.id ?? current.occasionId,
        occasionSlug: selectedOccasionFromState.slug ?? current.occasionSlug,
        occasionName: selectedOccasionFromState.name ?? current.occasionName
      }));
    }

    if (wishlistPrefill) {
      setWizard((current) => ({
        ...current,
        preferredColours:
          wishlistPrefill.preferredColours?.length
            ? wishlistPrefill.preferredColours
            : current.preferredColours,
        styleKeywords:
          wishlistPrefill.styleKeywords?.length
            ? mergeUnique([...current.styleKeywords, ...wishlistPrefill.styleKeywords])
            : current.styleKeywords,
        accessories: wishlistPrefill.accessories?.length ? wishlistPrefill.accessories : current.accessories
      }));
    }

    if (remixPrefill?.moment) {
      const moment = remixPrefill.moment;
      const occasionSlug = moment.occasion?.trim().toLowerCase().replace(/\s+/g, '-');
      setWizard((current) => ({
        ...current,
        title: `${moment.name} Remix`,
        occasionId: `occasion-${occasionSlug}`,
        occasionSlug,
        occasionName: moment.occasion ?? current.occasionName,
        requiredDate: moment.requiredDate,
        maximumBudget: String(moment.budget ?? current.maximumBudget),
        preferredColours: moment.preferredColours ?? current.preferredColours,
        avoidedColours: moment.avoidedColours ?? current.avoidedColours,
        accessories: moment.accessoryCategories ?? current.accessories,
        size: moment.size ?? current.size,
        deliveryAddressId:
          moment.deliveryAddressSnapshot?.id ?? current.deliveryAddressId,
        styleKeywords: moment.styleKeywords ?? current.styleKeywords,
        remix: buildRemixState(remixPrefill)
      }));
      setStep(5);
    }
  }, [location.state]);

  const selectedOccasion = useMemo(
    () => occasions.find((occasion) => occasion.id === wizard.occasionId),
    [occasions, wizard.occasionId]
  );
  const selectedAddress =
    addresses.find((address) => address.id === wizard.deliveryAddressId) ?? null;
  const theme = themeFromOccasion(selectedOccasion);
  const accessoryOptions = useMemo(
    () => accessoryOptionsFromOccasion(selectedOccasion),
    [selectedOccasion]
  );

  function updateWizard(fields) {
    if (recommendation) {
      setRecommendation(null);
      setSavedCombinationIds([]);
      setWishlistedCombinationIds([]);
    }
    setWizard((current) => ({ ...current, ...fields }));
  }

  function selectOccasion(occasion) {
    const allowedAccessories = new Set(
      accessoryOptionsFromOccasion(occasion).map((item) => item.value)
    );
    const nextAccessories = wizard.accessories.filter((item) => allowedAccessories.has(item));
    updateWizard({
      occasionId: occasion.id,
      occasionSlug: occasion.slug,
      occasionName: occasion.name,
      accessories: nextAccessories.length
        ? nextAccessories
        : wizard.accessories.includes(NO_ACCESSORY_OPTION)
          ? [NO_ACCESSORY_OPTION]
          : []
    });
  }

  function changePreferredColour(colourName) {
    const nextPreferredColours = togglePreferredColour(wizard.preferredColours, colourName);
    updateWizard({
      preferredColours: nextPreferredColours,
      avoidedColours: wizard.avoidedColours.filter((item) => !nextPreferredColours.includes(item))
    });
    setErrors((current) => ({ ...current, preferredColours: '' }));
  }

  function changeAvoidedColour(colourName) {
    updateWizard({
      avoidedColours: toggleAvoidedColour(wizard.avoidedColours, wizard.preferredColours, colourName)
    });
    setErrors((current) => ({ ...current, preferredColours: '' }));
  }

  function changeAccessory(accessoryName) {
    updateWizard({ accessories: toggleAccessory(wizard.accessories, accessoryName) });
  }

  function updateRemixItem(sourceProductId, fields) {
    if (!wizard.remix) {
      return;
    }
    updateWizard({
      remix: {
        ...wizard.remix,
        itemEdits: wizard.remix.itemEdits.map((item) =>
          item.sourceProductId === sourceProductId ? { ...item, ...fields } : item
        )
      }
    });
  }

  function goNext() {
    const nextErrors = validateStep(step, wizard, addresses);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) {
      return;
    }
    setStep((current) => Math.min(current + 1, 5));
  }

  function goBack() {
    setErrors({});
    setStep((current) => Math.max(current - 1, 1));
  }

  function jumpToStep(targetStep) {
    setErrors({});
    setStep(targetStep);
  }

  function resetBuilder() {
    if (!window.confirm('Reset your saved Moment Builder draft?')) {
      return;
    }

    clearDraftFromStorage();
    setWizard(getDefaultWizardState(user));
    setStep(1);
    setErrors({});
    setRecommendation(null);
    setSavedCombinationIds([]);
    setWishlistedCombinationIds([]);
    showToast('Moment Builder draft reset.', 'success');
  }

  async function handleGenerate() {
    const nextErrors = validateStep(5, wizard, addresses);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length || isGenerating) {
      return;
    }

    setIsGenerating(true);
    setGenerationStageIndex(0);
    try {
      const response = await apiClient.generateMoment(buildGeneratePayload(wizard, addresses, user));
      setRecommendation(response.data.recommendation);
      setSavedCombinationIds([]);
      setWishlistedCombinationIds([]);
      clearDraftFromStorage();
      showToast('Your moment is ready.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    } finally {
      setIsGenerating(false);
    }
  }

  async function handleSaveCombination(combination) {
    const combinationId = combination?.combinationId;
    if (!combinationId) {
      showToast('Choose a valid generated combination before saving.', 'error');
      return;
    }
    if (savedCombinationIds.includes(combinationId)) {
      showToast('This combination is already saved.', 'info');
      return;
    }

    try {
      const response = await apiClient.saveMoment({
        name: wizard.title || null,
        requestNameSuggestions: true,
        selectedCombinationId: combinationId,
        selectedCombination: combination,
        preferences: buildGeneratePayload(wizard, addresses, user)
      });
      setSavedCombinationIds((current) => [...current, combinationId]);
      const suggestedName = response.data.nameSuggestions?.[0];
      showToast(suggestedName ? `Moment saved. Suggested name: ${suggestedName}` : 'Moment saved successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function handleToggleWishlist(combinationId) {
    const combination = recommendation?.combinations?.find((item) => item.combinationId === combinationId);
    if (!combination) {
      return;
    }

    const alreadyWishlisted = wishlistedCombinationIds.includes(combinationId);
    try {
      if (alreadyWishlisted) {
        await Promise.all(combination.selectedProducts.map((product) => apiClient.removeWishlistItem(product.productId)));
      } else {
        await Promise.all(combination.selectedProducts.map((product) => apiClient.addWishlistItem(product.productId)));
      }
      setWishlistedCombinationIds((current) =>
        alreadyWishlisted ? current.filter((item) => item !== combinationId) : [...current, combinationId]
      );
      showToast(alreadyWishlisted ? 'Removed these pieces from your wishlist.' : 'Added these pieces to your wishlist.', alreadyWishlisted ? 'info' : 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function handleWishlistProduct(productId) {
    try {
      await apiClient.addWishlistItem(productId);
      showToast('Added this piece to your wishlist.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  function clearRecommendationResults() {
    setRecommendation(null);
    setSavedCombinationIds([]);
    setWishlistedCombinationIds([]);
    showToast('You can adjust your preferences and generate again.', 'info');
  }

  if (status.isLoading) {
    return <StatusView title="Loading builder" message="Preparing occasion themes, profile defaults, and catalogue context." />;
  }

  if (status.error) {
    return <StatusView title="Moment Builder unavailable" message={status.error} tone="error" />;
  }

  return (
    <section className="stack">
      <div className="page-heading split-heading">
        <div>
          <p className="eyebrow">Moment Builder</p>
          <h2>Plan your look in five guided, visual steps.</h2>
        </div>
        <button type="button" className="ghost-button compact-button" onClick={resetBuilder}>
          Reset draft
        </button>
      </div>

      {restored ? <p className="builder-restore-note">Your unfinished draft was restored from this browser.</p> : null}

      <section
        className="feature-card builder-shell"
        style={{
          '--builder-start': theme.gradientStart,
          '--builder-end': theme.gradientEnd,
          '--builder-accent': theme.accentColour
        }}
        data-theme={selectedOccasion?.slug ?? 'default'}
      >
        <div className="split-heading builder-heading-row">
          <div>
            <p className="eyebrow">Step {step} of 5</p>
            <h2>{STEP_TITLES[step - 1]}</h2>
          </div>
          <StepProgress step={step} />
        </div>

        <div className="builder-step-actions" aria-label="Moment builder navigation">
          <button type="button" className="ghost-button" onClick={goBack} disabled={step === 1 || isGenerating}>
            Back
          </button>
          <button type="button" className="primary-button" onClick={goNext} disabled={step === 5 || isGenerating}>
            Next
          </button>
        </div>

        <div className="builder-step-panel" key={step}>
          {step === 1 ? (
            <div className="stack">
              <div className="split-heading compact-split">
                <div>
                  <h3>Choose your moment</h3>
                  <p className="subtle-copy">Pick one occasion, then add the date and an optional title.</p>
                </div>
              </div>

              <div className="form-grid two-column">
                <label>
                  <span>Required delivery date</span>
                  <input
                    type="date"
                    min={TODAY_ISO}
                    value={wizard.requiredDate}
                    onChange={(event) => updateWizard({ requiredDate: event.target.value })}
                  />
                </label>
                <label>
                  <span>Moment title</span>
                  <input
                    value={wizard.title}
                    onChange={(event) => updateWizard({ title: event.target.value })}
                    placeholder="Optional title for this plan"
                  />
                </label>
              </div>
              {errors.requiredDate ? <p className="form-error">{errors.requiredDate}</p> : null}

              <div className="builder-occasion-grid">
                {dedupeOccasions(occasions).map((occasion) => (
                  <OccasionCard
                    key={occasion.id}
                    occasion={occasion}
                    active={wizard.occasionId === occasion.id}
                    profileGender={user?.gender}
                    onSelect={() => selectOccasion(occasion)}
                  />
                ))}
              </div>
              {errors.occasionId ? <p className="form-error">{errors.occasionId}</p> : null}
            </div>
          ) : null}

          {step === 2 ? (
            <div className="stack">
              <div className="builder-intro-card">
                <h3>Set total budget</h3>
                <p>The total cost of clothing and selected accessories will remain within this amount.</p>
              </div>

              <div className="builder-budget-grid">
                {BUDGET_OPTIONS.map((option) => {
                  const active = wizard.budgetOptionId === option.id;
                  return (
                    <button
                      key={option.id}
                      type="button"
                      className={`builder-option-card builder-budget-card${active ? ' active' : ''}`}
                      onClick={() => updateWizard(selectBudgetOption(option.id, wizard.maximumBudget))}
                      aria-pressed={active}
                    >
                      <strong>{option.label}</strong>
                      <span>
                        {option.requiresInput ? 'Choose your own upper spend limit.' : `Maximum spend: ${formatCurrency(option.maximumBudget)}`}
                      </span>
                    </button>
                  );
                })}
              </div>

              {['7500-plus', 'custom'].includes(wizard.budgetOptionId) ? (
                <label>
                  <span>Maximum budget in INR</span>
                  <input
                    type="number"
                    min="500"
                    max="250000"
                    step="1"
                    value={wizard.maximumBudget}
                    onChange={(event) => updateWizard({ maximumBudget: event.target.value })}
                    placeholder="Enter a whole number amount"
                  />
                </label>
              ) : null}

              {errors.maximumBudget ? <p className="form-error">{errors.maximumBudget}</p> : null}
            </div>
          ) : null}

          {step === 3 ? (
            <div className="stack">
              <div className="builder-colour-section">
                <div className="split-heading compact-split">
                  <div>
                    <h3>Preferred colours</h3>
                    <p className="subtle-copy">Choose as many as you like. Selecting “No preference” clears the rest.</p>
                  </div>
                </div>
                <div className="builder-swatch-grid">
                  {COLOUR_SWATCHES.map((colour) => {
                    const active = wizard.preferredColours.includes(colour.name);
                    return (
                      <button
                        key={colour.name}
                        type="button"
                        className={`builder-swatch-card${active ? ' active' : ''}`}
                        onClick={() => changePreferredColour(colour.name)}
                        aria-pressed={active}
                      >
                        <span
                          className={`builder-swatch-display${colour.textTone === 'dark' ? ' dark-tone' : ''}`}
                          style={{ background: colour.hex }}
                        />
                        <span>{colour.name}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="builder-colour-section">
                <div className="split-heading compact-split">
                  <div>
                    <h3>Colours to avoid</h3>
                    <p className="subtle-copy">A colour cannot appear in both preferred and avoided lists.</p>
                  </div>
                </div>
                <div className="builder-swatch-grid">
                  {COLOUR_SWATCHES.filter((colour) => colour.name !== NO_PREFERENCE_COLOUR).map((colour) => {
                    const blocked = wizard.preferredColours.includes(colour.name);
                    const active = wizard.avoidedColours.includes(colour.name);
                    return (
                      <button
                        key={`avoid-${colour.name}`}
                        type="button"
                        className={`builder-swatch-card builder-avoid-card${active ? ' active' : ''}`}
                        onClick={() => changeAvoidedColour(colour.name)}
                        aria-pressed={active}
                        disabled={blocked}
                      >
                        <span
                          className={`builder-swatch-display${colour.textTone === 'dark' ? ' dark-tone' : ''}`}
                          style={{ background: colour.hex }}
                        />
                        <span>{colour.name}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
              {errors.preferredColours ? <p className="form-error">{errors.preferredColours}</p> : null}
            </div>
          ) : null}

          {step === 4 ? (
            <div className="stack">
              <div className="builder-intro-card">
                <h3>Choose accessories</h3>
                <p>This step is optional. Pick none, one, or several add-ons for the look.</p>
              </div>

              <div className="builder-accessory-grid">
                {accessoryOptions.map((accessory) => {
                  const active = wizard.accessories.includes(accessory.value);
                  return (
                    <button
                      key={accessory.value}
                      type="button"
                      className={`builder-option-card builder-accessory-card${active ? ' active' : ''}`}
                      onClick={() => changeAccessory(accessory.value)}
                      aria-pressed={active}
                    >
                      <span className="builder-accessory-icon" aria-hidden="true">
                        {accessory === 'Footwear' ? '👟' : ''}
                        {accessory === 'Handbag' ? '👜' : ''}
                        {accessory === 'Jewellery' ? '✨' : ''}
                        {accessory === 'Watch' ? '⌚' : ''}
                        {accessory === 'Belt' ? '◐' : ''}
                        {accessory === 'Sunglasses' ? '🕶️' : ''}
                        {accessory === 'Scarf' ? '🧣' : ''}
                        {accessory === NO_ACCESSORY_OPTION ? '—' : ''}
                      </span>
                      <strong>{accessory.label}</strong>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}

          {step === 5 ? (
            <div className="stack">
              <div className="builder-summary-layout">
                <div className="builder-summary-column">
                  <div className="builder-intro-card">
                    <h3>Size and delivery</h3>
                    <p>Confirm your fit, address, and full plan before generating recommendations.</p>
                  </div>

                  <div className="builder-size-grid">
                    {SIZE_OPTIONS.map((size) => {
                      const active = wizard.size === size;
                      return (
                        <button
                          key={size}
                          type="button"
                          className={`builder-size-card${active ? ' active' : ''}`}
                          onClick={() => updateWizard({ size })}
                          aria-pressed={active}
                        >
                          {size}
                        </button>
                      );
                    })}
                  </div>
                  {errors.size ? <p className="form-error">{errors.size}</p> : null}

                  {addresses.length ? (
                    <div className="builder-address-card">
                      <div className="split-heading compact-split">
                        <div>
                          <p className="eyebrow">Delivery address</p>
                          <h3>{selectedAddress?.label ?? 'Select your default address'}</h3>
                        </div>
                        <Link className="ghost-button compact-button button-link" to="/profile">
                          Change address
                        </Link>
                      </div>
                      <div className="builder-address-list">
                        {addresses.map((address) => (
                          <label key={address.id} className={`builder-address-option${wizard.deliveryAddressId === address.id ? ' active' : ''}`}>
                            <input
                              type="radio"
                              name="deliveryAddress"
                              value={address.id}
                              checked={wizard.deliveryAddressId === address.id}
                              onChange={() => updateWizard({ deliveryAddressId: address.id })}
                            />
                            <span>
                              <strong>{address.label}</strong>
                              <small>{[address.addressLine1, address.city, address.state].filter(Boolean).join(', ')}</small>
                            </span>
                          </label>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <StatusView
                      title="Address required"
                      message="Add a delivery address in Profile before generating your first moment."
                      action={<Link className="primary-button compact-button button-link" to="/profile">Go to Profile</Link>}
                    />
                  )}
                  {errors.deliveryAddressId ? <p className="form-error">{errors.deliveryAddressId}</p> : null}

                  {wizard.remix ? (
                    <div className="builder-address-card">
                      <div className="split-heading compact-split">
                        <div>
                          <p className="eyebrow">Remix Look</p>
                          <h3>Adjust each saved piece before generating fresh combinations</h3>
                        </div>
                      </div>
                      <div className="builder-selected-list">
                        {wizard.remix.itemEdits.map((item) => (
                          <article key={item.sourceProductId} className="mini-card builder-selected-item">
                            <div className="card-copy">
                              <p className="eyebrow">{item.category}</p>
                              <h3>{item.role}</h3>
                              <p>Current shade: {item.currentColour}</p>
                              <div className="inline-actions wrap-actions">
                                <button
                                  type="button"
                                  className={`ghost-button compact-button${item.action === 'keep' ? ' active' : ''}`}
                                  onClick={() => updateRemixItem(item.sourceProductId, { action: 'keep' })}
                                >
                                  Keep It
                                </button>
                                <button
                                  type="button"
                                  className={`ghost-button compact-button${item.action === 'swap' ? ' active' : ''}`}
                                  onClick={() => updateRemixItem(item.sourceProductId, { action: 'swap' })}
                                >
                                  Switch It Up
                                </button>
                              </div>
                              <label>
                                <span>Pick a Shade</span>
                                <select
                                  value={item.preferredColour}
                                  onChange={(event) =>
                                    updateRemixItem(item.sourceProductId, {
                                      preferredColour: event.target.value
                                    })}
                                >
                                  <option value={NO_PREFERENCE_COLOUR}>Any Shade</option>
                                  {item.availableColours.map((colour) => (
                                    <option key={`${item.sourceProductId}-${colour}`} value={colour}>
                                      {colour}
                                    </option>
                                  ))}
                                </select>
                              </label>
                            </div>
                          </article>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>

                <aside className="builder-summary-card">
                  <p className="eyebrow">Selection summary</p>
                  <SummaryRow label="Moment" value={wizard.occasionName || 'Not chosen'} onEdit={() => jumpToStep(1)} />
                  <SummaryRow label="Required date" value={formatDateLabel(wizard.requiredDate)} onEdit={() => jumpToStep(1)} />
                  <SummaryRow
                    label="Budget"
                    value={wizard.maximumBudget ? formatCurrency(wizard.maximumBudget) : 'Not chosen'}
                    onEdit={() => jumpToStep(2)}
                  />
                  <SummaryRow
                    label="Colours"
                    value={wizard.preferredColours.join(', ') || 'No preference set'}
                    onEdit={() => jumpToStep(3)}
                  />
                  <SummaryRow
                    label="Accessories"
                    value={
                      wizard.accessories.includes(NO_ACCESSORY_OPTION)
                        ? 'None'
                        : wizard.accessories.map((item) => displayAccessory(item)).join(', ') || 'No accessories selected'
                    }
                    onEdit={() => jumpToStep(4)}
                  />
                  <SummaryRow label="Size" value={wizard.size || 'Not chosen'} onEdit={() => jumpToStep(5)} />
                  <SummaryRow
                    label="Address"
                    value={selectedAddress?.label || 'Address required'}
                    onEdit={() => jumpToStep(5)}
                  />
                  <button
                    type="button"
                    className="primary-button builder-generate-button"
                    onClick={handleGenerate}
                    disabled={isGenerating || !addresses.length}
                  >
                    {isGenerating ? GENERATION_STAGES[generationStageIndex] : 'Generate My Moment'}
                  </button>
                </aside>
              </div>
            </div>
          ) : null}
        </div>

      </section>

      {recommendation ? (
        <div ref={resultRef}>
          <RecommendationResult
            recommendation={recommendation}
            deliveryAddress={selectedAddress}
            savedCombinationIds={savedCombinationIds}
            wishlistedCombinationIds={wishlistedCombinationIds}
            onSaveCombination={handleSaveCombination}
            onToggleWishlist={handleToggleWishlist}
            onWishlistProduct={handleWishlistProduct}
            onClearResults={clearRecommendationResults}
          />
        </div>
      ) : null}
    </section>
  );
}
