import { privacyPageUrl } from '../utils/privacyLinks';

export function PrivacyNotice({ className = '', children }) {
  return (
    <p className={`small text-muted ${className}`.trim()}>
      {children || <>Please review the <a href={privacyPageUrl()}>Apex Hub Privacy Policy</a>. This notice explains our data practices; continuing does not itself record consent.</>}
    </p>
  );
}

export function PrivacyFooterLinks({ className = '' }) {
  return (
    <nav aria-label="Privacy information" className={`small ${className}`.trim()}>
      <a href={privacyPageUrl()}>Privacy</a><span aria-hidden="true"> · </span>
      <a href={privacyPageUrl('cookies-policy.html')}>Cookies</a><span aria-hidden="true"> · </span>
      <button type="button" className="privacy-cookie-settings-link" onClick={() => window.dispatchEvent(new Event('apex:open-consent-settings'))}>Cookie settings</button>
    </nav>
  );
}

export default PrivacyNotice;
