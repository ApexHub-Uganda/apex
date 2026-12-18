import { useState } from 'react';
import { FiLock } from 'react-icons/fi';
import { Modal } from './Modal';
import { periodUnlockRequestsService } from '../services/moduleService';
import { extractApiError, notify } from '../utils/notify';

/**
 * Modal prompting a user to explain why a previous (ended) academic period must be altered.
 * Submits a token-secured unlock request to the school admin.
 */
export function PeriodUnlockRequestModal({
  show,
  onHide,
  periodType,
  periodRecord,
  onSubmitted,
}) {
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    const clean = reason.trim();
    if (!clean) {
      notify.error('Please enter a reason explaining why this previous period needs to be edited.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await periodUnlockRequestsService.create({
        period_type: periodType,
        period_id: periodRecord.id,
        reason: clean,
      });
      notify.success(res?.message || 'Unlock request sent to school admin.');
      setReason('');
      onSubmitted?.(res);
      onHide?.();
    } catch (err) {
      notify.error(extractApiError(err, 'Unable to submit unlock request.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      show={show}
      onHide={onHide}
      title="Request permission to alter previous period"
      footer={(
        <div className="d-flex gap-2 ms-auto">
          <button type="button" className="btn btn-outline-secondary" onClick={onHide} disabled={submitting}>
            Cancel
          </button>
          <button type="button" className="btn btn-primary" onClick={handleSubmit} disabled={submitting || !reason.trim()}>
            {submitting ? 'Sending…' : 'Send unlock request'}
          </button>
        </div>
      )}
    >
      <div className="alert alert-warning small d-flex align-items-start gap-2">
        <FiLock className="mt-1 flex-shrink-0" />
        <div>
          <strong>{periodRecord?.name || 'This period'}</strong> has already ended and cannot be deleted or edited directly.
          Submit a request explaining why an edit is needed. A school admin will review it and issue a one-time unlock token.
        </div>
      </div>
      <div>
        <label className="form-label small fw-semibold" htmlFor="period-unlock-reason">
          Reason for altering this period <span className="text-danger">*</span>
        </label>
        <textarea
          id="period-unlock-reason"
          className="form-control"
          rows={3}
          placeholder="Explain what needs to be corrected and why…"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </div>
    </Modal>
  );
}

export default PeriodUnlockRequestModal;
