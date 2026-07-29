import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import ImageWithFallback from '../components/ImageWithFallback';
import { useToast } from '../components/ToastProvider';
import { useAuth } from '../context/AuthContext';

const GENDER_OPTIONS = ['', 'Woman', 'Man', 'Non-binary', 'Prefer not to say'];

const initialForm = {
  name: '',
  email: '',
  phone: '',
  gender: '',
  password: '',
  recipientName: '',
  addressPhone: '',
  addressLine1: '',
  addressLine2: '',
  city: '',
  state: '',
  postalCode: '',
  country: 'India'
};

const registerSlides = [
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

export default function RegisterPage() {
  const { register, isAuthenticated } = useAuth();
  const { showToast } = useToast();
  const [form, setForm] = useState(initialForm);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [activeSlide, setActiveSlide] = useState(0);

  useEffect(() => {
    const intervalId = window.setInterval(() => {
      setActiveSlide((current) => (current + 1) % registerSlides.length);
    }, 4200);

    return () => window.clearInterval(intervalId);
  }, []);

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setError('');

    try {
      await register({
        name: form.name,
        email: form.email,
        phone: form.phone,
        gender: form.gender,
        password: form.password,
        addresses: [
          {
            label: 'Home',
            recipientName: form.recipientName || form.name,
            phone: form.addressPhone || form.phone,
            addressLine1: form.addressLine1,
            addressLine2: form.addressLine2,
            city: form.city,
            state: form.state,
            postalCode: form.postalCode,
            country: form.country
          }
        ]
      });
    } catch (requestError) {
      setError(requestError.message);
      showToast(requestError.message, 'error');
    } finally {
      setIsSubmitting(false);
    }
  }

  const currentSlide = registerSlides[activeSlide];

  return (
    <div className="auth-layout">
      <section className="hero-panel fashion-hero register-hero">
        <div>
          <p className="eyebrow">Fashion-led planning</p>
          <h1>Build occasion looks around your date, budget, mood and delivery destination.</h1>
          <p>
            Myntra Moments turns profile preferences into polished combinations that feel colourful,
            practical and actually shoppable.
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
            {registerSlides.map((slide, index) => (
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
            {registerSlides.map((slide, index) => (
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
            <h2>Colour aware</h2>
            <p>Blend your palette preferences into complete outfit and accessory combinations.</p>
          </article>
          <article>
            <h2>Budget balanced</h2>
            <p>Keep apparel, footwear and accents aligned to one realistic spend target.</p>
          </article>
          <article>
            <h2>Delivery ready</h2>
            <p>Use your address and date to support recommendations you can actually count on.</p>
          </article>
        </div>
      </section>

      <section className="form-panel">
        <div className="panel-card">
          <p className="eyebrow">Create your profile</p>
          <h2>Registration signs you in instantly.</h2>
          <p className="subtle-copy">Login can remain lightweight for now because this phase centers on registration and active sessions.</p>
          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="form-grid two-column">
              {[
                ['name', 'Name', 'text'],
                ['email', 'Email', 'email'],
                ['phone', 'Phone', 'text'],
                ['password', 'Password', 'password'],
                ['addressLine1', 'Address line 1', 'text'],
                ['addressLine2', 'Address line 2', 'text'],
                ['city', 'City', 'text'],
                ['state', 'State', 'text'],
                ['postalCode', 'Postal code', 'text'],
                ['country', 'Country', 'text']
              ].map(([name, label, type]) => (
                <label key={name} className={name === 'addressLine1' || name === 'addressLine2' ? 'field-span' : ''}>
                  <span>{label}</span>
                  <input name={name} type={type} minLength={name === 'password' ? 8 : undefined} value={form[name]} onChange={updateField} required={!['addressLine2'].includes(name)} />
                </label>
              ))}
              <label>
                <span>Gender</span>
                <select name="gender" value={form.gender} onChange={updateField}>
                  {GENDER_OPTIONS.map((option) => (
                    <option key={option || 'empty'} value={option}>
                      {option || 'Select gender'}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {error ? <p className="form-error">{error}</p> : null}
            <button type="submit" className="primary-button" disabled={isSubmitting}>
              {isSubmitting ? 'Creating account...' : 'Create account'}
            </button>
          </form>
          <p className="subtle-copy">Already have an account? <Link className="inline-link" to="/login">Login</Link></p>
        </div>
      </section>
    </div>
  );
}
