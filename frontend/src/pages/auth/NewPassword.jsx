import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { motion } from 'framer-motion';
import { FiArrowLeft, FiLock } from 'react-icons/fi';
import { authService } from '../../services/authService';
import { extractApiError } from '../../utils/notify';
import { PASSWORD_RESET_EMAIL_KEY, PASSWORD_RESET_GRANT_KEY } from './ResetPassword';

export function NewPassword() {
  const navigate = useNavigate();
  const location = useLocation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const resetToken = sessionStorage.getItem(PASSWORD_RESET_GRANT_KEY) || '';
  const email = location.state?.email || sessionStorage.getItem(PASSWORD_RESET_EMAIL_KEY) || '';
  const { register, handleSubmit, watch, formState: { errors } } = useForm();
  const password = watch('password');

  useEffect(() => {
    if (!resetToken || !email) {
      navigate(email ? '/reset-password' : '/forgot-password', {
        replace: true,
        state: email ? { email } : undefined,
      });
    }
  }, [email, navigate, resetToken]);

  const onSubmit = async (values) => {
    if (!resetToken || busy) return;
    setBusy(true);
    setError('');
    try {
      const result = await authService.completePasswordReset({
        resetToken,
        newPassword: values.password,
      });
      sessionStorage.removeItem(PASSWORD_RESET_GRANT_KEY);
      sessionStorage.removeItem(PASSWORD_RESET_EMAIL_KEY);
      navigate('/login', {
        replace: true,
        state: { message: result?.message || 'Password reset successful. You can sign in now.' },
      });
    } catch (requestError) {
      const message = extractApiError(requestError, 'Unable to reset your password. Please try again.');
      setError(message);
      if (requestError?.response?.data?.reset_token || /authorization is invalid or expired/i.test(message)) {
        sessionStorage.removeItem(PASSWORD_RESET_GRANT_KEY);
      }
    } finally {
      setBusy(false);
    }
  };

  if (!resetToken || !email) return null;

  return (
    <motion.div className="apex-glass p-4 p-md-5" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <Link to="/reset-password" state={{ email }} className="d-inline-flex align-items-center gap-1 small text-muted mb-3">
        <FiArrowLeft /> Back to code verification
      </Link>
      <h2 className="fw-bold mb-1">Create a new password</h2>
      <p className="text-muted mb-4 small">For <strong>{email}</strong>.</p>

      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        <div className="mb-3">
          <label className="form-label small fw-medium" htmlFor="new-password">New password</label>
          <div className="position-relative">
            <FiLock className="position-absolute text-muted" style={{ left: 12, top: '50%', transform: 'translateY(-50%)' }} />
            <input
              id="new-password"
              type="password"
              autoComplete="new-password"
              className={`form-control ps-5${errors.password ? ' is-invalid' : ''}`}
              disabled={busy}
              {...register('password', {
                required: 'Password is required.',
                minLength: { value: 8, message: 'Use at least 8 characters.' },
              })}
            />
            {errors.password && <div className="invalid-feedback">{errors.password.message}</div>}
          </div>
        </div>

        <div className="mb-4">
          <label className="form-label small fw-medium" htmlFor="confirm-password">Confirm password</label>
          <input
            id="confirm-password"
            type="password"
            autoComplete="new-password"
            className={`form-control${errors.confirm_password ? ' is-invalid' : ''}`}
            disabled={busy}
            {...register('confirm_password', {
              required: 'Please confirm your password.',
              validate: (value) => value === password || 'Passwords do not match.',
            })}
          />
          {errors.confirm_password && <div className="invalid-feedback">{errors.confirm_password.message}</div>}
        </div>

        {error && <div className="alert alert-danger py-2" role="alert">{error}</div>}
        <button type="submit" className="btn btn-primary w-100 py-2" disabled={busy}>
          {busy ? 'Updating password…' : 'Save new password'}
        </button>
      </form>
    </motion.div>
  );
}

export default NewPassword;
