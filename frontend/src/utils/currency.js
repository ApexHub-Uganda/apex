export const SUPPORTED_CURRENCIES = [
  { code: 'UGX', label: 'UGX - Ugandan Shilling' },
  { code: 'USD', label: 'USD - US Dollar' },
  { code: 'KES', label: 'KES - Kenyan Shilling' },
  { code: 'RWF', label: 'RWF - Rwandan Franc' },
  { code: 'TZS', label: 'TZS - Tanzanian Shilling' },
];

export const DEFAULT_CURRENCY = 'UGX';

export const formatCurrency = (amount, currency = DEFAULT_CURRENCY) => {
  const value = Number(amount);
  if (!Number.isFinite(value)) return '—';

  try {
    const fractionDigits = new Intl.NumberFormat('en', {
      style: 'currency',
      currency,
    }).resolvedOptions().maximumFractionDigits;
    return new Intl.NumberFormat('en', {
      style: 'currency',
      currency,
      currencyDisplay: 'code',
      minimumFractionDigits: 0,
      maximumFractionDigits: fractionDigits,
    }).format(value);
  } catch {
    return `${currency} ${value.toLocaleString('en', { maximumFractionDigits: 2 })}`;
  }
};

export const convertCurrency = (amount, fromCurrency, toCurrency, rates) => {
  const value = Number(amount);
  if (!Number.isFinite(value)) return null;
  if (fromCurrency === toCurrency) return value;

  const rateTable = rates?.rates;
  const fromRate = Number(rateTable?.[fromCurrency]);
  const toRate = Number(rateTable?.[toCurrency]);
  if (!Number.isFinite(fromRate) || fromRate <= 0 || !Number.isFinite(toRate) || toRate <= 0) {
    return null;
  }

  return (value / fromRate) * toRate;
};

export const formatCurrencyBreakdown = (totals, fallbackCurrency = DEFAULT_CURRENCY) => {
  if (!Array.isArray(totals) || totals.length === 0) return '—';
  return totals
    .map(({ amount, currency }) => formatCurrency(amount, currency || fallbackCurrency))
    .join(' · ');
};

export const convertCurrencyBreakdown = (totals, targetCurrency, rates) => {
  if (!Array.isArray(totals) || totals.length === 0) return 0;
  let convertedTotal = 0;
  for (const item of totals) {
    const converted = convertCurrency(item.amount, item.currency, targetCurrency, rates);
    if (converted === null) return null;
    convertedTotal += converted;
  }
  return convertedTotal;
};

export const formatCurrencyForDisplay = (amount, sourceCurrency, targetCurrency, rates) => {
  const converted = convertCurrency(amount, sourceCurrency, targetCurrency, rates);
  return converted === null
    ? formatCurrency(amount, sourceCurrency)
    : formatCurrency(converted, targetCurrency);
};

export const formatCurrencyBreakdownForDisplay = (totals, targetCurrency, rates) => {
  const converted = convertCurrencyBreakdown(totals, targetCurrency, rates);
  return converted === null
    ? formatCurrencyBreakdown(totals)
    : formatCurrency(converted, targetCurrency);
};

export const convertCurrencyChartForDisplay = (chart, targetCurrency, rates) => {
  if (!chart?.datasets?.length) return chart;
  const currencyCodes = new Set(SUPPORTED_CURRENCIES.map(({ code }) => code));
  const convertedDatasets = chart.datasets.map((dataset) => {
    const sourceCurrency = String(dataset.label || '').toUpperCase();
    if (!currencyCodes.has(sourceCurrency)) return null;
    const data = (dataset.data || []).map((amount) => (
      convertCurrency(amount, sourceCurrency, targetCurrency, rates)
    ));
    return data.some((amount) => amount === null) ? null : data;
  });
  if (convertedDatasets.some((dataset) => dataset === null)) return chart;

  const pointCount = Math.max(0, ...convertedDatasets.map((dataset) => dataset.length));
  const totals = Array.from({ length: pointCount }, (_, index) => (
    convertedDatasets.reduce((sum, dataset) => sum + (dataset[index] || 0), 0)
  ));
  return {
    ...chart,
    datasets: [{ ...chart.datasets[0], label: targetCurrency, data: totals }],
  };
};