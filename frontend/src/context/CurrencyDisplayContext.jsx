import { createContext, useContext, useEffect, useState } from 'react';
import { DEFAULT_CURRENCY, SUPPORTED_CURRENCIES } from '../utils/currency';
import { readFunctionalPreference, writeFunctionalPreference } from '../utils/consentStorage';

const STORAGE_KEY = 'apex_admin_display_currency';
const SUPPORTED_CODES = new Set(SUPPORTED_CURRENCIES.map(({ code }) => code));
const CurrencyDisplayContext = createContext(null);

const readStoredCurrency = () => {
  try {
    const stored = readFunctionalPreference(STORAGE_KEY);
    return SUPPORTED_CODES.has(stored) ? stored : DEFAULT_CURRENCY;
  } catch {
    return DEFAULT_CURRENCY;
  }
};

export function CurrencyDisplayProvider({ children }) {
  const [displayCurrency, setDisplayCurrency] = useState(readStoredCurrency);

  useEffect(() => {
    try {
      writeFunctionalPreference(STORAGE_KEY, displayCurrency);
    } catch {
      // The preference remains active for the current session.
    }
  }, [displayCurrency]);

  useEffect(() => {
    const persistCurrentPreference = (event) => {
      if (event.detail?.categories?.functional) {
        writeFunctionalPreference(STORAGE_KEY, displayCurrency);
      }
    };
    window.addEventListener('apex:consent-changed', persistCurrentPreference);
    return () => window.removeEventListener('apex:consent-changed', persistCurrentPreference);
  }, [displayCurrency]);

  return (
    <CurrencyDisplayContext.Provider value={{ displayCurrency, setDisplayCurrency }}>
      {children}
    </CurrencyDisplayContext.Provider>
  );
}

export function useCurrencyDisplay() {
  const context = useContext(CurrencyDisplayContext);
  if (!context) throw new Error('useCurrencyDisplay must be used within CurrencyDisplayProvider');
  return context;
}
