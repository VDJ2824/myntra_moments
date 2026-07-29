import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiClient } from '../api/client';
import ImageWithFallback from '../components/ImageWithFallback';
import { useAuth } from '../context/AuthContext';
import { getOccasionCover } from '../moment-builder/occasionCover';
import StatusView from '../components/StatusView';
import { dedupeOccasions } from '../moment-builder/displayOccasions';

const firstMomentSlides = [
  {
    title: 'Sunset Soiree',
    subtitle: 'Coral tailoring, gold accents and quick planning for nights that need polish.',
    image: '/images/register/sunset-soiree.png',
    alt: 'Model in a coral tailored evening outfit with warm sunset styling.'
  },
  {
    title: 'Weekend Escape',
    subtitle: 'Soft resort layers and pastel moodboarding for easy, light packing.',
    image: '/images/register/weekend-escape.png',
    alt: 'Model in pastel travel-ready fashion with a light vacation mood.'
  },
  {
    title: 'Festive Pulse',
    subtitle: 'Warm festive dressing with accessories and delivery reality already in mind.',
    image: '/images/register/festive-pulse.png',
    alt: 'Model in a contemporary festive outfit with warm orange and rose tones.'
  }
];

function Carousel({ slides }) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  useEffect(() => {
    if (isPaused || slides.length <= 1) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      setActiveIndex((current) => (current + 1) % slides.length);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [isPaused, slides.length]);

  const activeSlide = slides[activeIndex];
  const hasSecondaryAction = Boolean(activeSlide.ctaHref && activeSlide.ctaLabel);

  return (
    <section
      className="hero-carousel"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
      onFocus={() => setIsPaused(true)}
      onBlur={() => setIsPaused(false)}
    >
      <div className="hero-copy">
        <p className="eyebrow">Your next outfit story</p>
        <h2>{activeSlide.title}</h2>
        <p>{activeSlide.subtitle}</p>
        <div className="hero-actions">
          <Link className="primary-button" to="/moments/builder">
            Start a Moment
          </Link>
          {hasSecondaryAction ? (
            <Link className="ghost-button" to={activeSlide.ctaHref}>
              {activeSlide.ctaLabel}
            </Link>
          ) : null}
        </div>
      </div>
      <div className="hero-media-wrap">
        <ImageWithFallback
          src={activeSlide.image?.optimizedUrls?.hero ?? activeSlide.image?.url}
          alt={activeSlide.image?.alt ?? activeSlide.title}
          className="hero-media"
          placeholderLabel={activeSlide.title?.[0] ?? 'M'}
        />
      </div>
      <div className="carousel-controls">
        <div className="carousel-dots" aria-label="Carousel slides">
          {slides.map((slide, index) => (
            <button
              key={slide.id}
              type="button"
              className={`carousel-dot${index === activeIndex ? ' active' : ''}`}
              aria-label={`Go to slide ${index + 1}`}
              onClick={() => setActiveIndex(index)}
            />
          ))}
        </div>
        <button type="button" className="ghost-button compact-button" onClick={() => setIsPaused((current) => !current)}>
          {isPaused ? 'Resume' : 'Pause'}
        </button>
      </div>
    </section>
  );
}

function FirstMomentHero() {
  const [activeSlide, setActiveSlide] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setActiveSlide((current) => (current + 1) % firstMomentSlides.length);
    }, 4200);
    return () => window.clearInterval(timer);
  }, []);

  const slide = firstMomentSlides[activeSlide];
  const featureCards = [
    {
      title: 'Style intelligence',
      text: 'Turn one occasion, one budget and one delivery date into a complete outfit direction.'
    },
    {
      title: 'Full-look planning',
      text: 'Coordinate apparel, footwear and accessories before you start browsing product cards.'
    },
    {
      title: 'Delivery-aware picks',
      text: 'Keep the recommendations practical by tying every look to your timeline and address.'
    }
  ];
  const detailCards = [
    {
      title: 'What your first moment gives you',
      items: [
        'A complete occasion-aware outfit direction instead of isolated products.',
        'Colour, budget and delivery constraints applied from the start.',
        'A cleaner path to saved moments and wishlist building.'
      ]
    },
    {
      title: 'How the flow works',
      text: 'Start with your occasion, required date, spend target and colour direction. Myntra Moments then shapes a practical look around those inputs and your active profile details.'
    }
  ];

  return (
    <section className="first-moment-shell stack">
      <section className="feature-card first-moment-hero">
        <div className="first-moment-copy">
          <span className="first-moment-pill">First moment experience</span>
          <p className="eyebrow">Curated occasion styling</p>
          <h2>Build your first styled moment with one clear starting point.</h2>
          <p>
            Start with your occasion, date, budget and delivery reality. We will shape the look around those inputs so your first recommendation already feels practical and polished.
          </p>
          <div className="hero-actions">
            <Link className="primary-button" to="/moments/builder">
              Start a Moment
            </Link>
            <Link className="ghost-button" to="/moments">
              Browse Moments
            </Link>
          </div>
        </div>

        <div className="first-moment-visual">
          <article className="first-moment-slide">
            <ImageWithFallback
              src={slide.image}
              alt={slide.alt}
              className="first-moment-image"
              placeholderLabel={slide.title[0]}
            />
            <div className="first-moment-overlay" />
            <div className="first-moment-slide-copy">
              <p className="eyebrow">{slide.title}</p>
              <h3>{slide.subtitle}</h3>
            </div>
          </article>
          <div className="first-moment-dots" aria-label="First moment fashion slides">
            {firstMomentSlides.map((item, index) => (
              <button
                key={item.title}
                type="button"
                className={`first-moment-dot${index === activeSlide ? ' active' : ''}`}
                aria-label={`Show ${item.title}`}
                onClick={() => setActiveSlide(index)}
              />
            ))}
          </div>
        </div>
      </section>

      <section className="first-moment-metrics">
        <article className="mini-card first-moment-metric first-moment-metric-wide">
          <p>Builder access</p>
          <strong>Live</strong>
          <span>Connected to your active session and profile details.</span>
        </article>
        <article className="mini-card first-moment-metric">
          <p>Looks planned</p>
          <strong>0</strong>
          <span>Perfect time to start the first one.</span>
        </article>
        <article className="mini-card first-moment-metric">
          <p>Saved moments</p>
          <strong>0</strong>
          <span>Your future accepted looks will appear here.</span>
        </article>
      </section>

      <section className="card-grid first-moment-feature-grid">
        {featureCards.map((card) => (
          <article key={card.title} className="feature-card first-moment-feature-card">
            <h3>{card.title}</h3>
            <p>{card.text}</p>
          </article>
        ))}
      </section>

      <section className="card-grid first-moment-detail-grid">
        <article className="feature-card first-moment-detail-card">
          <h3>{detailCards[0].title}</h3>
          <ul className="clean-list">
            {detailCards[0].items.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>
        <article className="feature-card first-moment-detail-card">
          <h3>{detailCards[1].title}</h3>
          <p>{detailCards[1].text}</p>
        </article>
      </section>
    </section>
  );
}

function OccasionCard({ occasion, profileGender }) {
  return (
    <article className="feature-card occasion-card moment-card">
      <div className="occasion-swatch" style={{ '--start': occasion.gradientStart, '--end': occasion.gradientEnd }} />
      <div className="moment-card__image-wrap">
        <ImageWithFallback
          src={getOccasionCover(occasion, profileGender, 'card')}
          alt={occasion.name}
          className="occasion-image moment-card__image"
          placeholderLabel={occasion.name[0]}
        />
      </div>
      <div className="card-copy moment-card__content">
        <div className="occasion-card-heading">
          <h3>{occasion.name}</h3>
        </div>
        <p
          className="moment-card__description"
          title={occasion.description}
          aria-label={occasion.description}
        >
          {occasion.description}
        </p>
      </div>
    </article>
  );
}

function ProductCard({ product }) {
  const image = product.primaryImage?.optimizedUrls?.card ?? product.primaryImage?.url;

  return (
    <article className="feature-card product-card">
      <ImageWithFallback src={image} alt={product.name} className="product-image" placeholderLabel={product.name[0]} />
      <div className="card-copy">
        <p className="eyebrow">{product.brand}</p>
        <h3>{product.name}</h3>
        <p>{product.styles.join(', ') || product.category}</p>
        <div className="price-row">
          <strong>₹{Math.round(product.discountedPrice)}</strong>
          <span>₹{Math.round(product.originalPrice)}</span>
        </div>
      </div>
    </article>
  );
}

function SkeletonGrid({ count = 3, className = '' }) {
  return (
    <div className={`card-grid ${className}`.trim()}>
      {Array.from({ length: count }).map((_, index) => (
        <article key={index} className="feature-card skeleton-card" aria-hidden="true">
          <div className="skeleton skeleton-image" />
          <div className="skeleton skeleton-line" />
          <div className="skeleton skeleton-line short" />
        </article>
      ))}
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [homepage, setHomepage] = useState(null);
  const [status, setStatus] = useState({ isLoading: true, error: '' });

  useEffect(() => {
    let ignore = false;

    async function loadHomepage() {
      try {
        const response = await apiClient.getHomepage();
        if (!ignore) {
          setHomepage(response.data);
          setStatus({ isLoading: false, error: '' });
        }
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadHomepage();

    return () => {
      ignore = true;
    };
  }, []);

  const savedMoment = homepage?.featuredSavedMoment;
  const hasCarousel = Boolean(homepage?.carousel?.length);
  const displayOccasions = dedupeOccasions(homepage?.occasions ?? []);
  const hasOccasions = Boolean(displayOccasions.length);
  const isFirstMomentExperience = !savedMoment;
  const sections = useMemo(
    () => [
      {
        title: 'Share your moment details',
        text: 'Choose the occasion, delivery date, budget and colour direction you want to build around.'
      },
      {
        title: 'We coordinate the full look',
        text: 'Apparel, footwear and accessories are balanced into one polished, occasion-aware combination.'
      },
      {
        title: 'Review before you commit',
        text: 'Use your default address and preferences to keep recommendations realistic and delivery-ready.'
      }
    ],
    []
  );

  if (status.isLoading) {
    return (
      <section className="stack">
        <div className="hero-carousel skeleton-card hero-skeleton" />
        <SkeletonGrid count={3} />
        <SkeletonGrid count={4} className="product-grid" />
      </section>
    );
  }

  if (status.error) {
    return <StatusView title="Homepage unavailable" message={status.error} tone="error" />;
  }

  if (!homepage) {
    return <StatusView title="Nothing to show yet" message="Homepage content has not been configured yet." />;
  }

  return (
    <section className="stack">
      {isFirstMomentExperience ? <FirstMomentHero /> : null}

      {!isFirstMomentExperience ? (
        hasCarousel ? (
          <Carousel slides={homepage.carousel} />
        ) : (
          <StatusView title="Carousel unavailable" message="Ask an admin to configure homepage slides." />
        )
      ) : null}

      <section className="stack">
        <div className="page-heading split-heading">
          <div>
            <p className="eyebrow">Moments</p>
            <h2>Pick an occasion and start with a styled direction.</h2>
          </div>
          {!isFirstMomentExperience && hasOccasions ? (
            <Link className="ghost-button" to="/moments">
              View all moments
            </Link>
          ) : null}
        </div>
        {displayOccasions.length ? (
          <div className="card-grid occasion-grid">
            {displayOccasions.map((occasion) => (
              <OccasionCard key={occasion.id} occasion={occasion} profileGender={user?.gender} />
            ))}
          </div>
        ) : isFirstMomentExperience ? null : (
          <StatusView title="No moments yet" message="Occasions will appear here once they are configured in the backend." />
        )}
      </section>

      <section className="feature-card story-card">
        <div className="page-heading">
          <p className="eyebrow">How it works</p>
          <h2>Fashion recommendations with delivery reality built in.</h2>
        </div>
        <div className="card-grid how-grid">
          {sections.map((section) => (
            <article key={section.title} className="mini-card">
              <h3>{section.title}</h3>
              <p>{section.text}</p>
            </article>
          ))}
        </div>
      </section>

      {savedMoment ? (
        <section className="feature-card saved-moment-callout">
          <div>
            <p className="eyebrow">Featured saved moment</p>
            <h2>{savedMoment.name}</h2>
            <p>{savedMoment.requiredDate ? `Required by ${new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(savedMoment.requiredDate))}` : 'Saved from your accepted recommendation.'}</p>
          </div>
          <dl className="detail-grid">
            <div>
              <dt>Occasion</dt>
              <dd>{savedMoment.occasion}</dd>
            </div>
            <div>
              <dt>Budget</dt>
              <dd>₹{savedMoment.budget}</dd>
            </div>
          </dl>
        </section>
      ) : null}

      <section className="stack">
        <div className="page-heading split-heading">
          <div>
            <p className="eyebrow">Featured products</p>
            <h2>Top-rated pieces to anchor your next look.</h2>
          </div>
        </div>
        {homepage.featuredProducts?.length ? (
          <div className="card-grid product-grid">
            {homepage.featuredProducts.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        ) : isFirstMomentExperience ? null : (
          <StatusView title="No featured products yet" message="Products will show here once the catalogue is populated." />
        )}
      </section>

      <footer className="site-footer">
        <div>
          <h3>Myntra Moments</h3>
          <p>Original fashion combinations designed for real occasions, budgets and delivery timelines.</p>
        </div>
        <div>
          <p className="footer-label">Accepted image sources</p>
          <p>Original imagery, AI-generated catalogue visuals, licensed datasets and owner-approved assets.</p>
        </div>
      </footer>
    </section>
  );
}
