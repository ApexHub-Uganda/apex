import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { FiArrowLeft, FiEdit2, FiLock, FiPlus, FiTrash2, FiUnlock } from 'react-icons/fi';
import PageHeader from '../../components/PageHeader';
import DataTable from '../../components/DataTable';
import ModuleEmptyState from '../../components/ModuleEmptyState';
import CurrentRecordPanel from '../../components/CurrentRecordPanel';
import PeriodUnlockRequestModal from '../../components/PeriodUnlockRequestModal';
import { Modal } from '../../components/Modal';
import { academicYearsService, periodUnlockRequestsService, termsService } from '../../services/moduleService';
import { usePermissions } from '../../hooks/usePermissions';
import { alert, extractApiError, notify } from '../../utils/notify';

const EMPTY_FORM = {
  name: '', academic_year: '', term_number: '', start_date: '', end_date: '',
  reporting_date: '', closing_date: '', is_current: false,
};

export function Terms() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const { canWriteFeature, isSchoolAdmin } = usePermissions();
  // Create: feature write; edit/delete/status: school admin only
  const canCreateFeature = isSchoolAdmin || canWriteFeature('terms');
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [endingCurrent, setEndingCurrent] = useState(false);
  const [unlockTarget, setUnlockTarget] = useState(null);

  const { data: listPayload, isLoading, isError } = useQuery({
    queryKey: ['terms', 'meta'],
    queryFn: () => termsService.listWithMeta({ page_size: 200 }),
  });

  const { data: approvedUnlockData, refetch: refetchUnlockTokens } = useQuery({
    queryKey: ['period-unlock-requests', 'term', 'approved'],
    queryFn: () => periodUnlockRequestsService.list({ period_type: 'term', status: 'approved' }),
  });

  const unlockTokensById = useMemo(() => {
    const map = {};
    (approvedUnlockData?.requests || []).forEach((req) => {
      if (req.period_id && req.unlock_token) {
        map[String(req.period_id)] = req.unlock_token;
      }
    });
    const urlToken = searchParams.get('unlock_token');
    const urlPeriodId = searchParams.get('period_id');
    if (urlToken && urlPeriodId) {
      map[String(urlPeriodId)] = urlToken;
    }
    return map;
  }, [approvedUnlockData?.requests, searchParams]);

  const terms = listPayload?.records ?? [];
  const listMeta = listPayload?.meta ?? null;
  const creationLocked = false;
  // School admin only may edit/end/delete current/future terms after create
  const canMutate = Boolean(isSchoolAdmin || listMeta?.can_mutate);
  const canCreate = canCreateFeature;
  const hideTermTable = false;

  const { data: years = [] } = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => academicYearsService.list(),
  });

  const openCreate = () => {
    const current = years.find((y) => y.is_current);
    setEditing(null);
    setForm({ ...EMPTY_FORM, academic_year: current?.id || '' });
    setShowModal(true);
  };

  const openEdit = (row) => {
    setEditing(row);
    setForm({
      name: row.name || '',
      academic_year: row.academic_year || '',
      term_number: row.term_number || '',
      start_date: row.start_date || '',
      end_date: row.end_date || '',
      reporting_date: row.reporting_date || '',
      closing_date: row.closing_date || '',
      is_current: row.is_current || false,
    });
    setShowModal(true);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload = {
        ...form,
        term_number: form.term_number ? Number(form.term_number) : null,
      };
      if (editing) {
        const token = editing.is_previous ? unlockTokensById[String(editing.id)] : '';
        const options = token ? { headers: { 'X-Period-Unlock-Token': token } } : {};
        await termsService.update(editing.id, payload, options);
        if (token) {
          if (searchParams.get('unlock_token')) setSearchParams({});
          await refetchUnlockTokens();
        }
        notify.success('Term updated.');
      } else {
        await termsService.create(payload);
        notify.success('Term created.');
      }
      await queryClient.invalidateQueries({ queryKey: ['terms'] });
      setShowModal(false);
    } catch (err) {
      notify.error(extractApiError(err, 'Unable to save term.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (row) => {
    const result = await alert.delete(`"${row.name || 'this term'}"`);
    if (!result.isConfirmed) return;
    setDeletingId(row.id);
    try {
      await termsService.delete(row.id);
      notify.success('Term deleted.');
      await queryClient.invalidateQueries({ queryKey: ['terms'] });
    } catch (err) {
      notify.error(extractApiError(err, 'Unable to delete term.'));
    } finally {
      setDeletingId(null);
    }
  };

  const resolveActiveTerm = () => {
    const active = listMeta?.active_record;
    if (!active?.id) return null;
    return terms.find((t) => String(t.id) === String(active.id)) || active;
  };

  const openEditCurrent = () => {
    const row = resolveActiveTerm();
    if (row) openEdit(row);
  };

  const handleEndCurrent = async () => {
    const row = resolveActiveTerm();
    if (!row?.id) return;
    const confirm = await alert.confirm({
      title: 'End current term?',
      text: `Mark “${row.name}” as ended so a new term can be created.`,
      confirmText: 'Yes, end term',
      cancelText: 'Cancel',
      icon: 'warning',
    });
    if (!confirm.isConfirmed) return;
    setEndingCurrent(true);
    try {
      const today = new Date().toISOString().slice(0, 10);
      await termsService.update(row.id, { is_current: false, end_date: today });
      notify.success('Term ended.');
      await queryClient.invalidateQueries({ queryKey: ['terms'] });
    } catch (err) {
      notify.error(extractApiError(err, 'Unable to end term.'));
    } finally {
      setEndingCurrent(false);
    }
  };

  const handleDeleteCurrent = async () => {
    const row = resolveActiveTerm();
    if (row) await handleDelete(row);
  };

  const columns = [
    { key: 'name', label: 'Term', accessor: 'name', sortable: true },
    { key: 'term_number', label: 'No.', accessor: 'term_number' },
    { key: 'academic_year_name', label: 'Academic Year', accessor: 'academic_year_name' },
    { key: 'start_date', label: 'Opens', accessor: 'start_date' },
    { key: 'end_date', label: 'Closes', accessor: 'end_date' },
    { key: 'reporting_date', label: 'Reporting', accessor: 'reporting_date' },
    { key: 'closing_date', label: 'Closing Day', accessor: 'closing_date' },
    {
      key: 'is_current',
      label: 'Status',
      render: (row) => (
        row.is_current
          ? <span className="badge text-bg-primary-subtle border text-primary">Current</span>
          : row.is_previous
            ? <span className="badge text-bg-secondary-subtle border text-secondary">Previous (Locked)</span>
            : <span className="badge text-bg-light border text-muted">Upcoming</span>
      ),
    },
    ...((canMutate || canCreateFeature) ? [{
      key: 'actions',
      label: '',
      render: (row) => {
        const unlockToken = unlockTokensById[String(row.id)];
        if (row.is_previous) {
          return (
            <div className="apex-table-row-actions">
              {unlockToken ? (
                <button
                  type="button"
                  className="btn btn-sm btn-warning d-inline-flex align-items-center gap-1"
                  onClick={(e) => { e.stopPropagation(); openEdit(row); }}
                  title="Edit using approved unlock token"
                >
                  <FiUnlock size={13} /> Edit
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
                  onClick={(e) => { e.stopPropagation(); setUnlockTarget(row); }}
                  title="Request permission to alter this previous term"
                >
                  <FiLock size={13} /> Unlock
                </button>
              )}
            </div>
          );
        }
        if (!canMutate) return null;
        return (
          <div className="apex-table-row-actions">
            <button
              type="button"
              className="btn btn-sm btn-outline-primary"
              onClick={(e) => { e.stopPropagation(); openEdit(row); }}
              title="Edit"
            >
              <FiEdit2 size={14} />
            </button>
            <button
              type="button"
              className="btn btn-sm btn-outline-danger"
              disabled={deletingId === row.id}
              onClick={(e) => { e.stopPropagation(); handleDelete(row); }}
              title="Delete"
            >
              {deletingId === row.id ? '…' : <FiTrash2 size={14} />}
            </button>
          </div>
        );
      },
    }] : []),
  ];

  return (
    <div>
      <div className="mb-3">
        <Link to="/school-admin/academics" className="small text-decoration-none text-muted">
          <FiArrowLeft className="me-1" /> Academics
        </Link>
      </div>

      {listMeta?.active_record && (
        <CurrentRecordPanel
          title="Current academic term"
          record={listMeta.active_record}
          lockReason={listMeta.lock_reason}
          creationLocked={creationLocked}
          type="term"
          canMutate={canMutate}
          onEdit={canMutate ? openEditCurrent : undefined}
          onEnd={canMutate ? handleEndCurrent : undefined}
          onDelete={canMutate ? handleDeleteCurrent : undefined}
          ending={endingCurrent}
          deleting={deletingId === listMeta.active_record.id}
        />
      )}

      <PageHeader
        title="Terms"
        subtitle="Uganda 3-term calendar — reporting dates, mid-term breaks, and term numbers"
        actions={canCreate && (
          <button type="button" className="btn btn-primary btn-sm d-inline-flex align-items-center gap-1" onClick={openCreate}>
            <FiPlus size={16} /> Add Term
          </button>
        )}
      />

      {isError ? (
        <div className="alert alert-danger">Unable to load terms.</div>
      ) : hideTermTable ? null : (
        <div className="apex-card p-2 p-md-3">
          <DataTable
            columns={columns}
            data={terms}
            loading={isLoading}
            scrollable
            onRowClick={(row) => {
              if (row.is_previous) {
                if (unlockTokensById[String(row.id)]) openEdit(row);
                else setUnlockTarget(row);
                return;
              }
              if (canMutate) openEdit(row);
            }}
            emptyState={(
              <ModuleEmptyState
                title={creationLocked ? 'Active term in progress' : 'No terms configured'}
                message={
                  creationLocked
                    ? (listMeta?.lock_reason || 'The current term must end before a new term can be created. Only a school admin can edit or close it early.')
                    : 'Set up Term 1, 2, and 3 for the academic year before fee structures.'
                }
                actionLabel={canCreate ? 'Add Term' : undefined}
                onAction={canCreate ? openCreate : undefined}
              />
            )}
          />
        </div>
      )}

      <Modal
        show={showModal}
        onHide={() => setShowModal(false)}
        title={editing ? 'Edit Term' : 'Add Term'}
        size="lg"
        footer={(
          <button type="button" className="btn btn-primary ms-auto" onClick={handleSave} disabled={saving}>
            {saving ? 'Saving…' : 'Save term'}
          </button>
        )}
      >
        <div className="row g-3 apex-form-grid">
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Term Name *</label>
            <input className="form-control" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Term 1" />
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Term Number</label>
            <select className="form-select" value={form.term_number} onChange={(e) => setForm({ ...form, term_number: e.target.value })}>
              <option value="">Select</option>
              <option value="1">1</option>
              <option value="2">2</option>
              <option value="3">3</option>
            </select>
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Academic Year *</label>
            <select className="form-select" value={form.academic_year} onChange={(e) => setForm({ ...form, academic_year: e.target.value })}>
              <option value="">Select year</option>
              {years.map((y) => <option key={y.id} value={y.id}>{y.name}</option>)}
            </select>
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium d-block">Current Term</label>
            <div className="form-check form-switch mt-2">
              <input type="checkbox" className="form-check-input" checked={form.is_current} onChange={(e) => setForm({ ...form, is_current: e.target.checked })} />
              <label className="form-check-label small">Mark as current term</label>
            </div>
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Start Date *</label>
            <input type="date" className="form-control" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">End Date *</label>
            <input type="date" className="form-control" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} />
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Reporting Date</label>
            <input type="date" className="form-control" value={form.reporting_date} onChange={(e) => setForm({ ...form, reporting_date: e.target.value })} />
          </div>
          <div className="col-12 col-md-6">
            <label className="form-label small fw-medium">Closing Date</label>
            <input type="date" className="form-control" value={form.closing_date} onChange={(e) => setForm({ ...form, closing_date: e.target.value })} />
          </div>
        </div>
      </Modal>

      <PeriodUnlockRequestModal
        show={Boolean(unlockTarget)}
        onHide={() => setUnlockTarget(null)}
        periodType="term"
        periodRecord={unlockTarget}
      />
    </div>
  );
}

export default Terms;