import ModulePage from '../../components/ModulePage';
import StatusBadge from '../../components/StatusBadge';
import { subscriptionsService } from '../../services/moduleService';
import { useCurrencyDisplay } from '../../context/CurrencyDisplayContext';
import { useCurrencyRates } from '../../hooks/useCurrencyRates';
import { formatCurrencyForDisplay } from '../../utils/currency';

const formatDate = (value) => {
  if (!value) return '—';
  return new Date(value).toLocaleDateString();
};

export function Subscriptions() {
  const { displayCurrency } = useCurrencyDisplay();
  const { data: rates } = useCurrencyRates();
  return (
    <ModulePage
      title="Subscriptions"
      subtitle="Monitor school subscription status and billing"
      queryKey={['subscriptions']}
      fetchData={() => subscriptionsService.list({ page_size: 100 })}
      readOnly
      columns={[
        { key: 'school', label: 'School', accessor: 'school', sortable: true },
        { key: 'plan', label: 'Plan', accessor: 'plan' },
        { key: 'amount', label: 'Amount', render: (row) => `${formatCurrencyForDisplay(row.amount, row.currency, displayCurrency, rates)}/mo` },
        { key: 'billing_cycle', label: 'Billing', accessor: 'billing_cycle' },
        { key: 'status', label: 'Status', render: (row) => <StatusBadge status={row.status} /> },
        { key: 'next_billing', label: 'Next Billing', render: (row) => formatDate(row.next_billing) },
        { key: 'auto_renew', label: 'Auto Renew', render: (row) => (row.auto_renew ? 'Yes' : 'No') },
      ]}
      extraActions={(row, { refetch }) => (
        <>
          {row.status !== 'active' && (
            <button
              className="btn btn-sm btn-outline-success"
              onClick={async () => { await subscriptionsService.activate(row.id); refetch(); }}
            >
              Activate
            </button>
          )}
          {row.status === 'active' && (
            <button
              className="btn btn-sm btn-outline-warning"
              onClick={async () => { await subscriptionsService.suspend(row.id); refetch(); }}
            >
              Suspend
            </button>
          )}
        </>
      )}
    />
  );
}

export default Subscriptions;