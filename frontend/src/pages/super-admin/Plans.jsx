import ModulePage from '../../components/ModulePage';
import StatusBadge from '../../components/StatusBadge';
import { plansService } from '../../services/moduleService';
import { useCurrencyDisplay } from '../../context/CurrencyDisplayContext';
import { useCurrencyRates } from '../../hooks/useCurrencyRates';
import { formatCurrencyForDisplay, SUPPORTED_CURRENCIES } from '../../utils/currency';

export function Plans() {
  const { displayCurrency } = useCurrencyDisplay();
  const { data: rates } = useCurrencyRates();
  return (
    <ModulePage
      title="Subscription Plans"
      subtitle="Configure pricing plans and feature tiers"
      queryKey={['plans']}
      fetchData={() => plansService.list({ page_size: 50 })}
      onUpdate={(id, data) => plansService.update(id, {
        name: data.name,
        description: data.description,
        price_monthly: data.price_monthly,
        price_yearly: data.price_yearly,
        currency: data.currency,
        max_students: 0,
        max_staff: 0,
        max_parents: 0,
        is_active: data.is_active !== 'false',
        is_public: data.is_public !== 'false',
      })}
      onDelete={(id) => plansService.delete(id)}
      columns={[
        { key: 'name', label: 'Plan Name', accessor: 'name', sortable: true },
        { key: 'slug', label: 'Slug', accessor: 'slug' },
        { key: 'price_monthly', label: 'Monthly', render: (row) => formatCurrencyForDisplay(row.price_monthly, row.currency, displayCurrency, rates) },
        { key: 'price_yearly', label: 'Yearly', render: (row) => formatCurrencyForDisplay(row.price_yearly, row.currency, displayCurrency, rates) },
        { key: 'is_active', label: 'Status', render: (row) => <StatusBadge status={row.is_active ? 'active' : 'inactive'} /> },
        { key: 'features', label: 'Features', render: (row) => (row.features?.length ? row.features.slice(0, 3).join(', ') + (row.features.length > 3 ? '…' : '') : '—') },
      ]}
      formFields={[
        { name: 'name', label: 'Plan Name', required: true },
        { name: 'slug', label: 'Slug', required: true, placeholder: 'e.g. premium' },
        { name: 'description', label: 'Description', type: 'textarea' },
        { name: 'price_monthly', label: 'Monthly Price', type: 'number', required: true },
        { name: 'price_yearly', label: 'Yearly Price', type: 'number' },
        {
          name: 'currency',
          label: 'Plan Currency',
          type: 'select',
          required: true,
          options: SUPPORTED_CURRENCIES.map(({ code, label }) => ({ value: code, label })),
        },
      ]}
    />
  );
}

export default Plans;