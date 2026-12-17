export const CONSENT_STORAGE_KEY = 'apex_cookie_consent';
export const CONSENT_POLICY_VERSION = '2026-12-17';

const FUNCTIONAL_KEYS = [
  'apex_theme',
  'apex_landing_theme',
  'apex_admin_display_currency',
  'apex_landing_currency',
  'apex.schoolBoundary.basemap',
  'apex_currency_rates_ugx_v1',
];

export function readConsent() {
  try {
    const value = JSON.parse(localStorage.getItem(CONSENT_STORAGE_KEY) || 'null');
    if (value?.policyVersion === CONSENT_POLICY_VERSION) return value;
    clearFunctionalPreferences();
    return null;
  } catch {
    clearFunctionalPreferences();
    return null;
  }
}

export function hasFunctionalConsent() {
  return readConsent()?.categories?.functional === true;
}

export function readFunctionalPreference(key, fallback = null) {
  if (!hasFunctionalConsent()) return fallback;
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

export function writeFunctionalPreference(key, value) {
  if (!hasFunctionalConsent()) return false;
  try {
    localStorage.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

export function clearFunctionalPreferences() {
  try {
    FUNCTIONAL_KEYS.forEach((key) => localStorage.removeItem(key));
  } catch {
    // Storage can be unavailable in private browsing or restricted contexts.
  }
}
