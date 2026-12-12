/**
 * ServiceIcon Component
 *
 * Displays a website/application favicon dynamically derived from the entry's
 * URL or title. Seamlessly falls back to the initial letter if loading fails or
 * no domain can be identified.
 */

import React, { useEffect, useState } from 'react';
import { extractDomain, getFaviconUrl } from '../../utils/favicon';

interface ServiceIconProps {
  url?: string | null;
  title: string;
  size?: 'sm' | 'md';
  className?: string;
}

export const ServiceIcon: React.FC<ServiceIconProps> = ({
  url,
  title,
  size = 'sm',
  className = '',
}) => {
  const [imageLoaded, setImageLoaded] = useState<boolean>(false);
  const [hasError, setHasError] = useState<boolean>(false);

  const domain = extractDomain(url, title);
  const initial = title && title.trim() ? title.trim().charAt(0).toUpperCase() : 'P';
  const iconUrl = domain && !hasError ? getFaviconUrl(domain) : null;

  // Reset loading & error state whenever url or title changes
  useEffect(() => {
    setImageLoaded(false);
    setHasError(false);
  }, [url, title]);

  const containerClass = size === 'md' ? 'detail-header-avatar' : 'password-card-avatar';

  return (
    <div className={`${containerClass} ${className}`} aria-hidden="true">
      {iconUrl && !hasError ? (
        <>
          <img
            src={iconUrl}
            alt=""
            className="service-favicon-img"
            onLoad={() => setImageLoaded(true)}
            onError={() => setHasError(true)}
            style={{ display: imageLoaded ? 'block' : 'none' }}
            loading="lazy"
          />
          {!imageLoaded && <span>{initial}</span>}
        </>
      ) : (
        <span>{initial}</span>
      )}
    </div>
  );
};
