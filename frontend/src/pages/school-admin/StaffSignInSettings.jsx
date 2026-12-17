import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FiCalendar, FiClock, FiInfo, FiTrash2 } from 'react-icons/fi';
import PageHeader from '../../components/PageHeader';
import { staffSignInScheduleService } from '../../services/moduleService';
import { extractApiError, notify } from '../../utils/notify';

const WEEKDAYS = [
  { value: 0, label: 'Monday' }, { value: 1, label: 'Tuesday' }, { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' }, { value: 4, label: 'Friday' }, { value: 5, label: 'Saturday' },
  { value: 6, label: 'Sunday' },
];

const EMPTY_SCHEDULE = { is_enabled: false, working_days: [], opens_at: '', closes_at: '' };
const EMPTY_OVERRIDE = { name: '', kind: 'closure', start_date: '', end_date: '', notes: '' };

export function StaffSignInSettings() {
  const queryClient = useQueryClient();
  const [schedule, setSchedule] = useState(EMPTY_SCHEDULE);
  const [exception, setException] = useState(EMPTY_OVERRIDE);

  const query = useQuery({
    queryKey: ['staff-sign-in-schedule'],
    queryFn: staffSignInScheduleService.get,
  });

  useEffect(() => {
    if (query.data?.schedule) setSchedule({ ...EMPTY_SCHEDULE, ...query.data.schedule });
  }, [query.data?.schedule]);

  const saveSchedule = useMutation({
    mutationFn: staffSignInScheduleService.save,
    onSuccess: async (result) => {
      notify.success(result?.message || 'Staff sign-in schedule saved.');
      await queryClient.invalidateQueries({ queryKey: ['staff-sign-in-schedule'] });
      await queryClient.invalidateQueries({ queryKey: ['staff-attendance-status'] });
    },
    onError: (error) => notify.error(extractApiError(error, 'Unable to save the staff sign-in schedule.')),
  });

  const createException = useMutation({
    mutationFn: staffSignInScheduleService.createCalendarOverride,
    onSuccess: async (result) => {
      setException(EMPTY_OVERRIDE);
      notify.success(result?.message || 'Staff calendar exception saved.');
      await queryClient.invalidateQueries({ queryKey: ['staff-sign-in-schedule'] });
      await queryClient.invalidateQueries({ queryKey: ['staff-attendance-status'] });
    },
    onError: (error) => notify.error(extractApiError(error, 'Unable to save this calendar exception.')),
  });

  const deleteException = useMutation({
    mutationFn: staffSignInScheduleService.deleteCalendarOverride,
    onSuccess: async () => {
      notify.success('Calendar exception removed.');
      await queryClient.invalidateQueries({ queryKey: ['staff-sign-in-schedule'] });
      await queryClient.invalidateQueries({ queryKey: ['staff-attendance-status'] });
    },
    onError: (error) => notify.error(extractApiError(error, 'Unable to remove this calendar exception.')),
  });

  const toggleDay = (day) => {
    setSchedule((current) => ({
      ...current,
      working_days: current.working_days.includes(day)
        ? current.working_days.filter((value) => value !== day)
        : [...current.working_days, day].sort((a, b) => a - b),
    }));
  };

  const onSaveSchedule = (event) => {
    event.preventDefault();
    saveSchedule.mutate({
      is_enabled: schedule.is_enabled,
      working_days: schedule.working_days,
      opens_at: schedule.opens_at || null,
      closes_at: schedule.closes_at || null,
    });
  };

  const onCreateException = (event) => {
    event.preventDefault();
    createException.mutate(exception);
  };

  if (query.isLoading) return <div className="py-5 text-center"><div className="spinner-border text-primary" role="status" /><span className="visually-hidden">Loading staff sign-in settings</span></div>;
  if (query.isError) return <div className="alert alert-danger" role="alert">Staff sign-in settings could not be loaded. <button type="button" className="btn btn-link p-0" onClick={() => query.refetch()}>Try again</button></div>;

  const availability = query.data?.availability;
  const exceptions = query.data?.overrides || [];

  return (
    <div>
      <PageHeader
        title="Staff sign-in times"
        subtitle="Set the school’s local working days and check-in window. The server applies the school timezone and academic calendar."
      />

      <div className="alert alert-info d-flex gap-2 align-items-start" role="note">
        <FiInfo className="mt-1 flex-shrink-0" />
        <div>
          <strong>Timezone: {query.data?.schedule?.timezone || 'school setting'}</strong>
          <div className="small">When schedule enforcement is off, existing attendance rules continue unchanged. When enabled, check-in requires an active term, a selected working day, configured hours, and no school closure. A staff workday exception can allow reporting during a term break or on a normally closed weekday; an explicit school closure always blocks check-in.</div>
        </div>
      </div>

      <section className="apex-card p-4 mb-4">
        <h2 className="h5 fw-bold d-flex align-items-center gap-2"><FiClock /> Sign-in window</h2>
        <form onSubmit={onSaveSchedule}>
          <div className="form-check form-switch my-3">
            <input
              id="schedule-enabled"
              type="checkbox"
              className="form-check-input"
              checked={Boolean(schedule.is_enabled)}
              onChange={(event) => setSchedule((current) => ({ ...current, is_enabled: event.target.checked }))}
            />
            <label className="form-check-label fw-semibold" htmlFor="schedule-enabled">Enforce this staff sign-in schedule</label>
          </div>

          <fieldset disabled={!schedule.is_enabled || saveSchedule.isPending}>
            <legend className="form-label small fw-semibold">Working days</legend>
            <div className="d-flex flex-wrap gap-3 mb-4">
              {WEEKDAYS.map((day) => (
                <label className="form-check d-flex align-items-center gap-2" key={day.value}>
                  <input className="form-check-input mt-0" type="checkbox" checked={schedule.working_days.includes(day.value)} onChange={() => toggleDay(day.value)} />
                  <span>{day.label}</span>
                </label>
              ))}
            </div>
            <div className="row g-3 mb-3">
              <div className="col-sm-6 col-lg-4">
                <label className="form-label" htmlFor="signin-opens">Sign-in opens</label>
                <input id="signin-opens" type="time" className="form-control" value={schedule.opens_at || ''} onChange={(event) => setSchedule((current) => ({ ...current, opens_at: event.target.value }))} required={schedule.is_enabled} />
              </div>
              <div className="col-sm-6 col-lg-4">
                <label className="form-label" htmlFor="signin-closes">Sign-in closes</label>
                <input id="signin-closes" type="time" className="form-control" value={schedule.closes_at || ''} onChange={(event) => setSchedule((current) => ({ ...current, closes_at: event.target.value }))} required={schedule.is_enabled} />
              </div>
            </div>
          </fieldset>
          {schedule.is_enabled && availability && (
            <p className={`small ${availability.available ? 'text-success' : 'text-warning'}`} role="status">Current availability: {availability.reason}</p>
          )}
          <button type="submit" className="btn btn-primary" disabled={saveSchedule.isPending}>
            {saveSchedule.isPending ? 'Saving…' : 'Save sign-in times'}
          </button>
        </form>
      </section>

      <section className="apex-card p-4 mb-4">
        <h2 className="h5 fw-bold d-flex align-items-center gap-2"><FiCalendar /> Holidays, closures and staff workday exceptions</h2>
        <p className="text-muted small">A closure blocks staff check-in for its dates. A staff workday exception overrides the academic term and weekday checks, but still observes this sign-in window. A closure takes precedence if date ranges overlap.</p>
        <form className="row g-3 align-items-end mb-4" onSubmit={onCreateException}>
          <div className="col-md-4">
            <label className="form-label" htmlFor="exception-name">Name</label>
            <input id="exception-name" className="form-control" value={exception.name} onChange={(event) => setException((current) => ({ ...current, name: event.target.value }))} maxLength={120} required />
          </div>
          <div className="col-md-4">
            <label className="form-label" htmlFor="exception-kind">Type</label>
            <select id="exception-kind" className="form-select" value={exception.kind} onChange={(event) => setException((current) => ({ ...current, kind: event.target.value }))}>
              <option value="closure">School holiday or closure</option>
              <option value="staff_workday">Staff workday exception</option>
            </select>
          </div>
          <div className="col-sm-6 col-md-2">
            <label className="form-label" htmlFor="exception-start">From</label>
            <input id="exception-start" type="date" className="form-control" value={exception.start_date} onChange={(event) => setException((current) => ({ ...current, start_date: event.target.value }))} required />
          </div>
          <div className="col-sm-6 col-md-2">
            <label className="form-label" htmlFor="exception-end">To</label>
            <input id="exception-end" type="date" className="form-control" value={exception.end_date} onChange={(event) => setException((current) => ({ ...current, end_date: event.target.value }))} required />
          </div>
          <div className="col-12">
            <label className="form-label" htmlFor="exception-notes">Notes (optional)</label>
            <input id="exception-notes" className="form-control" value={exception.notes} onChange={(event) => setException((current) => ({ ...current, notes: event.target.value }))} maxLength={500} />
          </div>
          <div className="col-12"><button className="btn btn-outline-primary" type="submit" disabled={createException.isPending}>{createException.isPending ? 'Saving…' : 'Add calendar date'}</button></div>
        </form>

        {exceptions.length === 0 ? <p className="text-muted small mb-0">No school-specific closures or staff workday exceptions are configured.</p> : (
          <div className="table-responsive">
            <table className="table align-middle mb-0">
              <thead><tr><th>Name</th><th>Type</th><th>Dates</th><th>Notes</th><th><span className="visually-hidden">Actions</span></th></tr></thead>
              <tbody>{exceptions.map((item) => (
                <tr key={item.id}>
                  <td className="fw-semibold">{item.name}</td>
                  <td>{item.kind === 'closure' ? 'Closure' : 'Staff workday'}</td>
                  <td>{item.start_date} – {item.end_date}</td>
                  <td className="text-muted small">{item.notes || '—'}</td>
                  <td className="text-end"><button type="button" className="btn btn-sm btn-outline-danger" aria-label={`Remove ${item.name}`} disabled={deleteException.isPending} onClick={() => deleteException.mutate(item.id)}><FiTrash2 /></button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default StaffSignInSettings;
