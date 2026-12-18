import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FiArrowLeft, FiRefreshCw } from 'react-icons/fi';
import { ApexLoader } from '../../components/ApexLoader';
import { authService } from '../../services/authService';
import { extractApiError, notify } from '../../utils/notify';

const OTP_LENGTH = 6;
export const PASSWORD_RESET_EMAIL_KEY = 'apex_password_reset_email';
export const PASSWORD_RESET_GRANT_KEY = 'apex_password_reset_grant';

function OtpInput({ value, onChange, disabled = false }) {
  const inputsRef = useRef([]);
  const digits = useMemo(() => {
    const chars = (value || '').split('');
    return Array.from({ length: OTP_LENGTH }, (_, index) => chars[index] || '');
  }, [value]);

  const focusIndex = (index) => {
    inputsRef.current[index]?.focus();
    inputsRef.current[index]?.select();
  };

  const updateDigit = (index, raw) => {
    const digit = raw.replace(/\D/g, '').slice(-1);
    const next = digits.map((item, idx) => (idx === index ? digit : item));
    onChange(next.join('').slice(0, OTP_LENGTH));
    if (digit && index < OTP_LENGTH - 1) {
      focusIndex(index + 1);
    }
  };

  const handleKeyDown = (index, event) => {
    if (event.key === 'Backspace' && !digits[index] && index > 0) {
      focusIndex(index - 1);
    }
    if (event.key === 'ArrowLeft' && index > 0) {
      event.preventDefault();
      focusIndex(index - 1);
    }
    if (event.key === 'ArrowRight' && index < OTP_LENGTH - 1) {
      event.preventDefault();
      focusIndex(index + 1);
    }
  };

  const handlePaste = (event) => {
    event.preventDefault();
    const pasted = event.clipboardData.getData('text').replace(/\D/g, '').slice(0, OTP_LENGTH);
    if (!pasted) return;
    onChange(pasted);
    focusIndex(Math.min(pasted.length, OTP_LENGTH) - 1);
  };

  return (
    <div className="d-flex justify-content-between gap-2" onPaste={handlePaste}>
      {digits.map((digit, index) => (
        <input
          key={index}
          ref={(node) => { inputsRef.current[index] = node; }}
          type="text"
          inputMode="numeric"
          autoComplete={index === 0 ? 'one-time-code' : 'off'}
          maxLength={1}
          className="form-control text-center fw-bold"
          style={{ fontSize: '1.35rem', letterSpacing: '0.08em', padding: '0.65rem 0' }}
          value={digit}
          disabled={disabled}
          aria-label={`Digit ${index + 1}`}
          onChange={(event) => updateDigit(index, event.target.value)}
          onKeyDown={(event) => handleKeyDown(index, event)}
          onFocus={(event) => event.target.select()}
        />
      ))}
    </div>
  );
}

export function ResetPassword() {
  const navigate = useNavigate();
  const location = useLocation();
  const email = location.state?.email || sessionStorage.getItem(PASSWORD_RESET_EMAIL_KEY) || '';
  const expiresInMinutes = location.state?.expiresInMinutes ?? 10;

  const [otp, setOtp] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [error, setError] = useState('');
  const attemptedCodeRef = useRef('');
  const verifyingRef = useRef(false);

  useEffect(() => {
    if (!email) {
      notify.warning('Start from the forgot password page to receive a verification code.');
      navigate('/forgot-password', { replace: true });
    }
  }, [email, navigate]);

  useEffect(() => {
    if (!cooldown) return undefined;
    const timer = window.setInterval(() => {
      setCooldown((value) => (value > 1 ? value - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldown]);

  const handleResend = async () => {
    if (!email || resending || verifying || cooldown > 0) return;
    setResending(true);
    setError('');
    try {
      const result = await authService.requestPasswordResetOtp(email);
      setOtp('');
      attemptedCodeRef.current = '';
      setCooldown(result?.data?.resend_cooldown_seconds ?? 60);
      notify.success(result?.message || 'A new verification code has been sent.');
    } catch (err) {
      notify.error(extractApiError(err, 'Unable to resend verification code.'));
    } finally {
      setResending(false);
    }
  };

  const verifyCode = useCallback(async (code) => {
    if (!email || code.length !== OTP_LENGTH || verifyingRef.current || attemptedCodeRef.current === code) return;
    attemptedCodeRef.current = code;
    verifyingRef.current = true;
    setVerifying(true);
    setError('');
    try {
      const result = await authService.verifyPasswordResetOtp({
        email,
        otp: code,
      });
      if (!result?.reset_token) throw new Error('Verification succeeded but the secure reset authorization was missing. Request a new code.');
      sessionStorage.setItem(PASSWORD_RESET_GRANT_KEY, result.reset_token);
      sessionStorage.setItem(PASSWORD_RESET_EMAIL_KEY, email);
      navigate('/reset-password/new', {
        replace: true,
        state: { email, expiresInMinutes: result.expires_in_minutes ?? 10 },
      });
    } catch (err) {
      setError(extractApiError(err, 'Unable to verify the code. Please try again.'));
    } finally {
      verifyingRef.current = false;
      setVerifying(false);
    }
  }, [email, navigate]);

  useEffect(() => {
    if (otp.length === OTP_LENGTH) verifyCode(otp);
  }, [otp, verifyCode]);

  const handleOtpChange = (value) => {
    setOtp(value);
    setError('');
    if (value.length < OTP_LENGTH) attemptedCodeRef.current = '';
  };

  const retryVerification = () => {
    attemptedCodeRef.current = '';
    verifyCode(otp);
  };

  if (!email) return null;

  return (
    <motion.div className="apex-glass p-4 p-md-5" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <Link to="/forgot-password" className="d-inline-flex align-items-center gap-1 small text-muted mb-3">
        <FiArrowLeft /> Change email
      </Link>

      <h2 className="fw-bold mb-1">Enter verification code</h2>
      <p className="text-muted mb-1 small">
        We sent a 6-digit code to <strong>{email}</strong>
      </p>
      <p className="text-muted mb-4 small">The code expires in {expiresInMinutes} minutes.</p>

      <div>
        <div className="mb-4">
          {verifying ? (
            <div className="d-flex justify-content-center align-items-center py-3" role="status" aria-label="Verifying code">
              <ApexLoader size="sm" showDots={false} />
            </div>
          ) : (
            <>
              <label className="form-label small fw-medium">Verification code</label>
              <OtpInput value={otp} onChange={handleOtpChange} disabled={resending} />
              {error && <div className="alert alert-danger py-2 mt-3 mb-0" role="alert">{error}</div>}
              <div className="d-flex justify-content-between align-items-center mt-2">
                <span className="small text-muted">Check your inbox and spam folder.</span>
                <button
                  type="button"
                  className="btn btn-link btn-sm p-0 text-decoration-none"
                  onClick={handleResend}
                  disabled={resending || cooldown > 0}
                >
                  <FiRefreshCw size={13} className="me-1" />
                  {resending
                    ? 'Sending…'
                    : cooldown > 0
                      ? `Resend in ${cooldown}s`
                      : 'Resend code'}
                </button>
              </div>
            </>
          )}
        </div>
        {!verifying && error && otp.length === OTP_LENGTH && (
          <button type="button" className="btn btn-outline-primary btn-sm" onClick={retryVerification} disabled={verifying || resending}>
            Try verification again
          </button>
        )}
      </div>

      <div className="text-center mt-4">
        <Link to="/login" className="small">Back to login</Link>
      </div>
    </motion.div>
  );
}

export default ResetPassword;
