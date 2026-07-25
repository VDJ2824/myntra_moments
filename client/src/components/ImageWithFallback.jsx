import { useState } from 'react';

export default function ImageWithFallback({ src, alt, className = '', placeholderLabel = 'M' }) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div className={`image-fallback ${className}`.trim()} aria-label={alt || 'Image placeholder'}>
        <span>{placeholderLabel}</span>
      </div>
    );
  }

  return <img src={src} alt={alt} className={className} loading="lazy" onError={() => setFailed(true)} />;
}
