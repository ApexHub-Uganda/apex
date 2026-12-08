import { useTenant } from './useTenant';
import { DEFAULT_CURRENCY, SUPPORTED_CURRENCIES } from '../utils/currency';

const SUPPORTED_CODES = new Set(SUPPORTED_CURRENCIES.map(({ code }) => code));

export function useSchoolCurrency() {
  const { tenant } = useTenant();
  const currency = tenant?.currency;
  return SUPPORTED_CODES.has(currency) ? currency : DEFAULT_CURRENCY;
}