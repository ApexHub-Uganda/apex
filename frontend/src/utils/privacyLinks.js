const DEFAULT_PAGES_ORIGIN = 'https://apexhub-uganda.github.io/apex/';

export function privacyPageUrl(page = 'privacy-policy.html') {
  const configuredBase = import.meta.env.VITE_PRIVACY_POLICY_BASE_URL;
  const base = configuredBase || (import.meta.env.DEV ? '/privacy_policy/' : DEFAULT_PAGES_ORIGIN);
  return `${base.replace(/\/?$/, '/')}${page.replace(/^\//, '')}`;
}

