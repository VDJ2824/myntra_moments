import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import ImageWithFallback from '../components/ImageWithFallback';
import { useToast } from '../components/ToastProvider';
import { useAuth } from '../context/AuthContext';

const slides = [
  {
    title: 'Sunset Soiree',
    subtitle: 'Coral tailoring, gold accents, low-stress delivery planning.',
    accent: 'Coral edit',
    image: '/images/register/sunset-soiree.png',
    alt: 'Model in a coral tailored evening outfit with warm sunset styling.',
    meta: ['Date night', 'Under Rs. 5000', '2-day dispatch'],
    palette: ['#ff5c84', '#ff9365', '#ffd0b6'],
    note: 'Built for statement evenings that still feel easy to wear.'
  },
  {
    title: 'Weekend Escape',
    subtitle: 'Pastel layers, airy fabrics and comfortable styling cues.',
    accent: 'Vacation board',
    image: '/images/register/weekend-escape.png',
    alt: 'Model in pastel travel-ready fashion with a light vacation mood.',
    meta: ['Pastel pink', 'Size-aware', 'Breathable picks'],
    palette: ['#7f56d9', '#c988ff', '#ffd7f0'],
    note: 'Perfect for light packing, bright moods and relaxed dressing.'
  },
  {
    title: 'Festive Pulse',
    subtitle: 'Rich colour stories with practical accessories already matched.',
    accent: 'Fest look',
    image: '/images/register/festive-pulse.png',
    alt: 'Model in a contemporary festive outfit with warm orange and rose tones.',
    meta: ['Accessories ready', 'Colour balanced', 'Address synced'],
    palette: ['#ff6b3d', '#ff4f7a', '#ffc56f'],
    note: 'Designed for sharper entrances without losing budget control.'
  }
];

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const { showToast } = useToast();
  const [form, setForm] = useState({ name: '', password: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [activeSlide, setActiveSlide] = useState(0);

  useEffect(() => {
    const intervalId = window.setInterval(() => {
      setActiveSlide((current) => (current + 1) % slides.length);
    }, 4200);

    return () => window.clearInterval(intervalId);
  }, []);

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setError('');

    try {
      await login({ name: form.name, password: form.password });
    } catch (requestError) {
      setError(requestError.message);
      showToast(requestError.message, 'error');
    } finally {
      setIsSubmitting(false);
    }
  }

  const currentSlide = slides[activeSlide];

  return (
    <div className="auth-layout">
      <section className="hero-panel fashion-hero register-hero">
        <div>
          <p className="eyebrow">Welcome back</p>
          <h1>Pick up your saved fashion moments with one simple sign-in.</h1>
          <p>
            Use the name and password from your existing account to restore your session and continue planning looks.
          </p>
        </div>

        <div className="register-showcase" aria-label="Preview of curated fashion moods">
          <article
            className="register-spotlight"
            style={{
              '--spotlight-start': currentSlide.palette[0],
              '--spotlight-mid': currentSlide.palette[1],
              '--spotlight-end': currentSlide.palette[2]
            }}
          >
            <ImageWithFallback
              src={currentSlide.image}
              alt={currentSlide.alt}
              className="register-spotlight-image"
              placeholderLabel={currentSlide.title[0]}
            />
            <div className="register-spotlight-overlay" />
            <div className="register-spotlight-copy">
              <span className="register-chip">{currentSlide.accent}</span>
              <h2>{currentSlide.title}</h2>
              <p>{currentSlide.subtitle}</p>
            </div>
            <div className="register-meta">
              {currentSlide.meta.map((item) => (
                <span key={item}>{item}</span>
              ))}
            </div>
          </article>

          <div className="register-sidecards" aria-hidden="true">
            {slides.map((slide, index) => (
              <article
                key={slide.title}
                className={`register-mini-card${index === activeSlide ? ' active' : ''}`}
                style={{
                  '--card-start': slide.palette[0],
                  '--card-end': slide.palette[1]
                }}
              >
                <ImageWithFallback
                  src={slide.image}
                  alt={slide.alt}
                  className="register-mini-image"
                  placeholderLabel={slide.title[0]}
                />
                <div className="register-mini-overlay" />
                <div className="register-mini-copy">
                  <span>{slide.accent}</span>
                  <strong>{slide.title}</strong>
                  <small>{slide.note}</small>
                </div>
              </article>
            ))}
          </div>

          <div className="register-dots" role="tablist" aria-label="Fashion mood slides">
            {slides.map((slide, index) => (
              <button
                key={slide.title}
                type="button"
                className={`register-dot${index === activeSlide ? ' active' : ''}`}
                onClick={() => setActiveSlide(index)}
                aria-label={`Show ${slide.title}`}
                aria-selected={index === activeSlide}
                role="tab"
              />
            ))}
          </div>
        </div>

        <div className="hero-grid">
          <article>
            <h2>Return faster</h2>
            <p>Get back to saved looks, wishlist items and delivery-ready planning without re-registering.</p>
          </article>
          <article>
            <h2>Name based</h2>
            <p>Sign in with the account name already stored in Myntra Moments and your password.</p>
          </article>
          <article>
            <h2>Session ready</h2>
            <p>Your secure cookie session restores protected routes as soon as login succeeds.</p>
          </article>
        </div>
      </section>

      <section className="form-panel">
        <div className="panel-card">
          <p className="eyebrow">Login</p>
          <h2>Use your saved account name.</h2>
          <p className="subtle-copy">This login flow verifies only your existing account name and password.</p>
          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="form-grid">
              <label>
                <span>Name</span>
                <input
                  name="name"
                  type="text"
                  value={form.name}
                  onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
                  required
                />
              </label>
              <label>
                <span>Password</span>
                <input
                  name="password"
                  type="password"
                  minLength={8}
                  value={form.password}
                  onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
                  required
                />
              </label>
            </div>
            {error ? <p className="form-error">{error}</p> : null}
            <button type="submit" className="primary-button" disabled={isSubmitting}>
              {isSubmitting ? 'Signing in...' : 'Login'}
            </button>
          </form>
          <p className="subtle-copy">New here? <Link className="inline-link" to="/register">Create an account</Link></p>
        </div>
      </section>
    </div>
  );
}
