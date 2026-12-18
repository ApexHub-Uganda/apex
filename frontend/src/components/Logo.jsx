export function Logo({ size = 40, showText = true, className = '' }) {
  return (
    <div className={`d-flex align-items-center gap-2 ${className}`}>
      <img
        className="apex-logo-icon"
        src="/assets/branding/apexhub_logo.svg"
        alt={showText ? '' : 'Apex Hub'}
        width={size}
        height={size}
        style={{ width: size, height: size, objectFit: 'contain', flex: '0 0 auto' }}
      />
      {showText && (
        <div className="apex-logo-text">
          <span
            className="apex-logo-name fw-bold d-block lh-1"
            style={{ fontFamily: 'var(--apex-font-display)', fontSize: size * 0.38 }}
          >
            Apex Hub
          </span>
          <span className="apex-logo-tagline" style={{ fontSize: size * 0.22 }}>
            The Easy Way
          </span>
        </div>
      )}
    </div>
  );
}

export default Logo;
