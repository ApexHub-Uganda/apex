import { useCallback, useEffect, useState } from 'react';
import { CONSENT_POLICY_VERSION, CONSENT_STORAGE_KEY, clearFunctionalPreferences, readConsent } from '../utils/consentStorage';
import './CookieConsent.css';

function storeChoice(functional) {
  const record = {
    policyVersion: CONSENT_POLICY_VERSION,
    categories: { essential: true, functional },
    decidedAt: new Date().toISOString(),
  };
  try {
    localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(record));
  } catch {
    // The choice still applies to this page session if browser storage is blocked.
  }
  if (!functional) clearFunctionalPreferences();
  window.dispatchEvent(new CustomEvent('apex:consent-changed', { detail: record }));
  return record;
}

export default function CookieConsent() {
  const [choice, setChoice] = useState(() => readConsent());
  const [open, setOpen] = useState(() => !readConsent());
  const [functional, setFunctional] = useState(() => readConsent()?.categories?.functional === true);
  const [customizing, setCustomizing] = useState(() => Boolean(readConsent()));

  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get('consent') === 'settings';
    if (requested) {
      setOpen(true);
      setCustomizing(true);
      const url = new URL(window.location.href);
      url.searchParams.delete('consent');
      window.history.replaceState({}, '', url);
    }
    const reopen = () => {
      const current = readConsent();
      setFunctional(current?.categories?.functional === true);
      setCustomizing(true);
      setOpen(true);
    };
    const onStorage = (event) => {
      if (event.key !== CONSENT_STORAGE_KEY) return;
      const current = readConsent();
      setChoice(current);
      setFunctional(current?.categories?.functional === true);
      setCustomizing(Boolean(current));
      setOpen(!current);
    };
    window.addEventListener('apex:open-consent-settings', reopen);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener('apex:open-consent-settings', reopen);
      window.removeEventListener('storage', onStorage);
    };
  }, []);

  const save = useCallback((allowFunctional) => {
    const record = storeChoice(allowFunctional);
    setChoice(record);
    setFunctional(allowFunctional);
    setOpen(false);
  }, []);

  return (
    <>
      {choice && !open && (
        <button
          type="button"
          className="apex-cookie-settings-trigger"
          onClick={() => setOpen(true)}
          aria-label="Open cookie and browser storage settings"
        >
          Cookie settings
        </button>
      )}
      {open && (
        <div className="apex-cookie-backdrop" role="presentation">
          <section className="apex-cookie-panel" role="dialog" aria-modal="true" aria-labelledby="apex-cookie-title">
            <div className="apex-cookie-heading">
              <div>
                <p className="apex-cookie-eyebrow">Apex Hub · Privacy</p>
                <h2 id="apex-cookie-title">Your cookie choices</h2>
                <p className="apex-cookie-intro">
                  We use essential storage to keep Apex Hub secure and working. You can allow optional functional storage for saved interface preferences and cached reference rates. Analytics and advertising storage are not enabled.
                </p>
              </div>
              {choice && <button className="apex-cookie-close" type="button" onClick={() => { setFunctional(choice.categories.functional); setOpen(false); }} aria-label="Close preferences">×</button>}
            </div>
            <a className="apex-cookie-policy-link" href="/privacy_policy/cookies-policy.html">Read the browser storage policy</a>
            {customizing && (
              <div className="apex-cookie-options" aria-label="Cookie categories">
                <div className="apex-cookie-category">
                  <div><strong>Essential</strong><p>Required for authentication, security, and remembering your privacy choice.</p></div>
                  <span className="apex-cookie-required">Always on</span>
                </div>
                <label className="apex-cookie-category apex-cookie-toggle-row">
                  <span><strong>Functional</strong><p>Save interface preferences such as theme, currency, and map style, and cache non-personal currency reference rates on this device.</p></span>
                  <input type="checkbox" checked={functional} onChange={(event) => setFunctional(event.target.checked)} aria-label="Allow functional storage" />
                </label>
              </div>
            )}
            <div className="apex-cookie-actions">
              <button type="button" className="apex-cookie-secondary" onClick={() => save(false)}>Reject optional</button>
              {customizing
                ? <button type="button" className="apex-cookie-secondary" onClick={() => save(functional)}>Save choices</button>
                : <button type="button" className="apex-cookie-secondary apex-cookie-customize" onClick={() => setCustomizing(true)}>Customize</button>}
              <button type="button" className="apex-cookie-primary" onClick={() => save(true)}>Accept all</button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
