import { useEffect, useRef, useState } from 'react';
import { authService } from '../../services/authService';
import './GoogleIdentityButton.css';

const GIS_SCRIPT_ID = 'google-identity-services';
const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

function loadGoogleIdentityServices() {
  if (window.google?.accounts?.oauth2) return Promise.resolve(window.google.accounts.oauth2);
  return new Promise((resolve, reject) => {
    let script = document.getElementById(GIS_SCRIPT_ID);
    if (!script) {
      script = document.createElement('script');
      script.id = GIS_SCRIPT_ID;
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
    script.addEventListener('load', () => {
      if (window.google?.accounts?.oauth2) resolve(window.google.accounts.oauth2);
      else reject(new Error('Google sign-in could not be initialized.'));
    }, { once: true });
    script.addEventListener('error', () => reject(new Error('Google sign-in could not be loaded. Check your connection and try again.')), { once: true });
  });
}

/** Starts Google's popup authorization flow and sends its one-time code to Apex Hub. */
export default function GoogleIdentityButton({ intent = 'signin', onCredential, disabled = false, onBusyChange, align = 'center' }) {
  const googleIdRef = useRef(null);
  const credentialHandlerRef = useRef(onCredential);
  const busyHandlerRef = useRef(onBusyChange);
  const busyRef = useRef(false);
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => { credentialHandlerRef.current = onCredential; }, [onCredential]);
  useEffect(() => { busyHandlerRef.current = onBusyChange; }, [onBusyChange]);

  useEffect(() => {
    let mounted = true;
    googleIdRef.current = null;
    setReady(false);
    if (!GOOGLE_CLIENT_ID) {
      setUnavailable(true);
      return undefined;
    }

    const initialize = async () => {
      try {
        const challenge = await authService.getGoogleNonce(intent);
        const googleId = await loadGoogleIdentityServices();
        if (!mounted) return;
        const codeClient = googleId.initCodeClient({
          client_id: GOOGLE_CLIENT_ID,
          ux_mode: 'popup',
          scope: 'openid email profile',
          select_account: true,
          state: challenge.nonce,
          callback: async (response) => {
            if (!mounted || busyRef.current) return;
            if (response?.error || !response?.code || response.state !== challenge.nonce) {
              setError(response?.error
                ? 'Google sign-in was canceled. You can try again or use your Apex Hub password.'
                : 'Google could not verify this sign-in request. Please try again.');
              initialize();
              return;
            }
            busyRef.current = true;
            setBusy(true);
            busyHandlerRef.current?.(true);
            setError('');
            try {
              await credentialHandlerRef.current({ code: response.code, state: response.state });
            } catch (requestError) {
              setError(
                requestError?.response?.data?.message
                  || requestError?.message
                  || 'Google sign-in could not be completed. Please try again.',
              );
              busyRef.current = false;
              setBusy(false);
              busyHandlerRef.current?.(false);
              initialize();
              return;
            }
            // A successful callback navigates or updates the account link state.
            busyRef.current = false;
            setBusy(false);
            busyHandlerRef.current?.(false);
            initialize();
          },
          error_callback: (popupError) => {
            if (!mounted) return;
            setError(popupError?.type === 'popup_closed'
              ? 'Google sign-in was canceled. You can try again or use your Apex Hub password.'
              : 'The Google sign-in window could not open. Allow pop-ups and try again.');
          },
        });
        googleIdRef.current = codeClient;
        setReady(true);
        setUnavailable(false);
      } catch (loadError) {
        if (!mounted) return;
        setError(loadError?.response?.data?.message || loadError.message || 'Google sign-in is temporarily unavailable.');
      }
    };

    initialize();
    return () => {
      mounted = false;
      googleIdRef.current = null;
      try { window.google?.accounts?.id?.cancel(); } catch { /* script may be unavailable */ }
    };
  }, [intent]);

  const startGoogleSignIn = () => {
    if (disabled || busy || !googleIdRef.current) return;
    setError('');
    try {
      googleIdRef.current.requestCode();
    } catch {
      setError('Google sign-in could not be opened. Please try again.');
    }
  };

  if (unavailable) {
    return <p className="small text-muted mb-0">Google sign-in is not configured for this environment.</p>;
  }

  return (
    <div className={`google-identity-control${align === 'left' ? ' google-identity-control-left' : ''}${disabled || busy ? ' google-identity-control-disabled' : ''}`}>
      <button
        type="button"
        className="google-identity-button"
        onClick={startGoogleSignIn}
        disabled={disabled || busy || !ready}
        aria-label={intent === 'link' ? 'Link Google account' : 'Continue with Google'}
      >
        <svg className="google-identity-logo" viewBox="0 0 48 48" aria-hidden="true" focusable="false">
          <path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11a9.4 9.4 0 0 1-4.1 6.2v5h6.6c3.9-3.6 6.1-8.8 6.1-14.9Z" />
          <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.8l-6.6-5c-1.8 1.2-4 1.9-6.9 1.9-5.3 0-9.8-3.6-11.4-8.4H5.8v5.2A20 20 0 0 0 24 44Z" />
          <path fill="#FBBC05" d="M12.6 27.7a12 12 0 0 1 0-7.4v-5.2H5.8a20 20 0 0 0 0 17.8l6.8-5.2Z" />
          <path fill="#EA4335" d="M24 11.9c3 0 5.7 1 7.8 3.1l5.8-5.8A19.4 19.4 0 0 0 24 4 20 20 0 0 0 5.8 15.1l6.8 5.2c1.6-4.8 6.1-8.4 11.4-8.4Z" />
        </svg>
        <span>{busy ? 'Connecting to Google…' : intent === 'link' ? 'Link Google account' : 'Continue with Google'}</span>
      </button>
      {error && <div className="text-danger small mt-2" role="alert">{error}</div>}
      {intent === 'link' && <p className="form-text mt-2 mb-0">Link a verified Google account with the same email as your Apex Hub account. Your school role and access remain unchanged.</p>}
    </div>
  );
}
