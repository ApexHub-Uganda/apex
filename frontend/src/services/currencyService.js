import api from './api';
import { SUPPORTED_CURRENCIES } from '../utils/currency';
import { readFunctionalPreference, writeFunctionalPreference } from '../utils/consentStorage';

const CACHE_KEY = 'apex_currency_rates_ugx_v1';
const LOCAL_CACHE_MAX_AGE = 30 * 24 * 60 * 60 * 1000;
const SUPPORTED_CODES = new Set(SUPPORTED_CURRENCIES.map(({ code }) => code));

const isUsableRatePayload = (payload, base) => (
  payload?.base === base
  && payload.rates
  && [...SUPPORTED_CODES].every((code) => Number.isFinite(Number(payload.rates[code]))
    && Number(payload.rates[code]) > 0)
);

const readLocalRates = (base) => {
  try {
    const stored = JSON.parse(readFunctionalPreference(CACHE_KEY) || 'null');
    if (
      stored?.savedAt
      && Date.now() - stored.savedAt <= LOCAL_CACHE_MAX_AGE
      && isUsableRatePayload(stored.payload, base)
    ) {
      return { ...stored.payload, stale: true };
    }
  } catch {
    return null;
  }
  return null;
};

export const currencyService = {
  async getRates(base = 'UGX') {
    if (!SUPPORTED_CODES.has(base)) {
      throw new Error('Unsupported currency.');
    }

    try {
      const { data } = await api.get('/platform/currency-rates/', { params: { base } });
      if (!isUsableRatePayload(data, base)) {
        throw new Error('The currency service returned incomplete rates.');
      }
      try {
        writeFunctionalPreference(CACHE_KEY, JSON.stringify({ payload: data, savedAt: Date.now() }));
      } catch {
        // The live response remains usable when browser storage is unavailable.
      }
      return data;
    } catch (error) {
      const cached = readLocalRates(base);
      if (cached) return cached;
      throw error;
    }
  },
};

export default currencyService;
