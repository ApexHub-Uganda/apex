import { useQuery } from '@tanstack/react-query';
import { currencyService } from '../services/currencyService';

export function useCurrencyRates() {
  return useQuery({
    queryKey: ['currency-rates', 'UGX'],
    queryFn: () => currencyService.getRates('UGX'),
    staleTime: 60 * 60 * 1000,
    gcTime: 7 * 24 * 60 * 60 * 1000,
    retry: 1,
    refetchOnWindowFocus: false,
  });
}