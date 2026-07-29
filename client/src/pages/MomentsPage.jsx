import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiClient } from '../api/client';
import ImageWithFallback from '../components/ImageWithFallback';
import { useAuth } from '../context/AuthContext';
import { getOccasionCover } from '../moment-builder/occasionCover';
import StatusView from '../components/StatusView';
import { dedupeOccasions } from '../moment-builder/displayOccasions';

export default function MomentsPage() {
  const { user } = useAuth();
  const [occasions, setOccasions] = useState([]);
  const [status, setStatus] = useState({ isLoading: true, error: '' });

  useEffect(() => {
    let ignore = false;

    async function loadOccasions() {
      try {
        const response = await apiClient.getOccasions();
        if (!ignore) {
          setOccasions(dedupeOccasions(response.data.occasions));
          setStatus({ isLoading: false, error: '' });
        }
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadOccasions();
    return () => {
      ignore = true;
    };
  }, []);

  if (status.isLoading) {
    return <StatusView title="Loading moments" message="Fetching configured occasion themes from the backend." />;
  }

  if (status.error) {
    return <StatusView title="Moments unavailable" message={status.error} tone="error" />;
  }

  return (
    <section className="stack">
      <div className="page-heading split-heading">
        <div>
          <p className="eyebrow">Moments</p>
          <h2>Start from a real occasion theme and build from there.</h2>
          <p>Every occasion here is loaded from the backend configuration used by the recommendation engine.</p>
        </div>
        <Link to="/moments/builder" className="primary-button compact-button">
          Start a Moment
        </Link>
      </div>
      {!occasions.length ? (
        <StatusView title="No occasions configured" message="Ask an admin to add occasion themes first." />
      ) : (
        <div className="card-grid occasion-grid">
          {occasions.map((occasion) => (
            <article key={occasion.id} className="feature-card occasion-card moment-card">
              <div className="occasion-swatch" style={{ '--start': occasion.gradientStart, '--end': occasion.gradientEnd }} />
              <div className="moment-card__image-wrap">
                <ImageWithFallback
                  src={getOccasionCover(occasion, user?.gender, 'card')}
                  alt={occasion.name}
                  className="occasion-image moment-card__image"
                  placeholderLabel={occasion.name[0]}
                />
              </div>
              <div className="card-copy moment-card__content">
                <h3>{occasion.name}</h3>
                <p
                  className="moment-card__description"
                  title={occasion.description}
                  aria-label={occasion.description}
                >
                  {occasion.description}
                </p>
                <div className="moment-card__action">
                  <Link className="ghost-button compact-button" to="/moments/builder" state={{ selectedOccasion: occasion }}>
                    Build for {occasion.name}
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
