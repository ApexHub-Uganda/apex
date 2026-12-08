import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { FiArrowLeft, FiDownload } from 'react-icons/fi';
import PageHeader from '../../components/PageHeader';
import DataTable from '../../components/DataTable';
import ModuleEmptyState from '../../components/ModuleEmptyState';
import { financeReportsService } from '../../services/moduleService';
import { usePermissions } from '../../hooks/usePermissions';
import { useSchoolCurrency } from '../../hooks/useSchoolCurrency';
import { extractApiError, notify } from '../../utils/notify';
import { formatCurrency } from '../../utils/currency';

const REPORT_TYPES = [
  { value: 'collections', label: 'Fee Collections' },
  { value: 'debtors', label: 'Outstanding Debtors' },
  { value: 'expenses', label: 'Expenses' },
  { value: 'aging', label: 'Debt aging' },
  { value: 'class_collections', label: 'Class collections' },
];

const getColumnsByType = (currency) => {
  const formatMoney = (amount) => formatCurrency(amount, currency);
  return {
  collections: [
    { key: 'payment_date', label: 'Date', accessor: 'payment_date' },
    { key: 'student', label: 'Student', accessor: 'student' },
    { key: 'admission_number', label: 'Admission', accessor: 'admission_number' },
    { key: 'fee_item', label: 'Fee Item', accessor: 'fee_item' },
    { key: 'amount', label: 'Amount', render: (row) => formatMoney(row.amount) },
    { key: 'payment_method', label: 'Method', accessor: 'payment_method' },
    { key: 'receipt_number', label: 'Receipt', accessor: 'receipt_number' },
  ],
  debtors: [
    { key: 'student', label: 'Student', accessor: 'student' },
    { key: 'admission_number', label: 'Admission', accessor: 'admission_number' },
    { key: 'class_name', label: 'Class', accessor: 'class_name' },
    { key: 'term', label: 'Term', accessor: 'term' },
    { key: 'balance', label: 'Balance', render: (row) => formatMoney(row.balance) },
  ],
  aging: [
    { key: 'student', label: 'Student', accessor: 'student' },
    { key: 'admission_number', label: 'Admission', accessor: 'admission_number' },
    { key: 'class_name', label: 'Class', accessor: 'class_name' },
    { key: 'balance', label: 'Balance', render: (row) => formatMoney(row.balance) },
    { key: 'days_overdue', label: 'Days overdue', accessor: 'days_overdue' },
    { key: 'bucket', label: 'Bucket', accessor: 'bucket' },
  ],
  class_collections: [
    { key: 'class_name', label: 'Class', accessor: 'class_name' },
    { key: 'total', label: 'Collected', render: (row) => formatMoney(row.total) },
    { key: 'count', label: 'Payments', accessor: 'count' },
  ],
  expenses: [
    { key: 'entry_date', label: 'Date', accessor: 'entry_date' },
    { key: 'description', label: 'Description', accessor: 'description' },
    { key: 'amount', label: 'Amount', render: (row) => formatMoney(row.amount) },
    { key: 'debit_account', label: 'Debit', accessor: 'debit_account' },
    { key: 'credit_account', label: 'Credit', accessor: 'credit_account' },
  ],
  };
};

export function FinanceReports() {
  const currency = useSchoolCurrency();
  const formatMoney = (amount) => formatCurrency(amount, currency);
  const { canReadFeature } = usePermissions();
  const canExport = canReadFeature('financial_reports');
  const [reportType, setReportType] = useState('collections');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const { data, isLoading, isError } = useQuery({
    queryKey: ['finance-reports', reportType, startDate, endDate],
    queryFn: () => financeReportsService.get({
      type: reportType,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    }),
    enabled: canExport,
  });

  const rows = data?.rows || [];
  const totals = data?.totals || {};
  const columnsByType = getColumnsByType(currency);

  const handleExport = async () => {
    try {
      await financeReportsService.downloadCsv({
        type: reportType,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      });
      notify.success('Report downloaded.');
    } catch (err) {
      notify.error(extractApiError(err, err?.message || 'Unable to download report.'));
    }
  };

  return (
    <div>
      <div className="mb-3">
        <Link to="/school-admin/finance" className="small text-decoration-none text-muted">
          <FiArrowLeft className="me-1" /> Finance
        </Link>
      </div>

      <PageHeader
        title="Financial Reports"
        subtitle="Generate and export finance reports"
        actions={canExport && (
          <button type="button" className="btn btn-outline-primary btn-sm d-inline-flex align-items-center gap-1" onClick={handleExport}>
            <FiDownload size={14} /> Export CSV
          </button>
        )}
      />

      {isError && <div className="alert alert-danger">Unable to load financial reports.</div>}

      <div className="apex-card p-3 p-md-4">
        <div className="d-flex flex-wrap gap-2 mb-3">
          <select className="form-select form-select-sm" style={{ width: 200 }} value={reportType} onChange={(e) => setReportType(e.target.value)}>
            {REPORT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
          <input type="date" className="form-control form-control-sm" style={{ width: 160 }} value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          <input type="date" className="form-control form-control-sm" style={{ width: 160 }} value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </div>

        {Object.keys(totals).length > 0 && (
          <div className="small text-muted mb-3">
            Totals: {Object.entries(totals).map(([k, v]) => `${k}: ${formatMoney(v)}`).join(' · ')}
          </div>
        )}

        <DataTable
          columns={columnsByType[reportType] || []}
          data={rows}
          loading={isLoading}
          searchable
          searchPlaceholder="Search report rows (student, class, receipt, amount…)"
          searchKeys={[
            'student', 'admission_number', 'class_name', 'fee_item', 'receipt_number',
            'payment_method', 'term', 'description', 'debit_account', 'credit_account',
            'bucket', 'amount', 'balance', 'total',
          ]}
          emptyState={(
            <ModuleEmptyState
              title="No report data"
              message="Adjust the report type or date range to see results."
            />
          )}
        />
      </div>
    </div>
  );
}

export default FinanceReports;
