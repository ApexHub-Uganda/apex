import { useCurrencyDisplay } from '../context/CurrencyDisplayContext';
import { useCurrencyRates } from '../hooks/useCurrencyRates';
import { SUPPORTED_CURRENCIES } from '../utils/currency';

export function CurrencyDisplayControl() {
  const { displayCurrency, setDisplayCurrency } = useCurrencyDisplay();
  const { data: rates, isError } = useCurrencyRates();
  const rateDescription = isError
    ? 'Exchange rates unavailable. Amounts remain in their stored currencies.'
    : rates?.stale
      ? `Using saved reference rates from ${rates.as_of || 'an earlier date'}.`
      : `Display currency. Reference rates as of ${rates?.as_of || 'the latest available date'}.`;

  return (
    <label className="d-flex align-items-center mb-0" title={rateDescription}>
      <span className="visually-hidden">Admin display currency</span>
      <select
        className="form-select form-select-sm py-1 px-2"
        style={{ width: 78 }}
        value={displayCurrency}
        onChange={(event) => setDisplayCurrency(event.target.value)}
        aria-label="Admin display currency"
      >
        {SUPPORTED_CURRENCIES.map(({ code }) => (
          <option key={code} value={code}>{code}</option>
        ))}
      </select>
    </label>
  );
}

export default CurrencyDisplayControl;