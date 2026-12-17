import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FiArrowLeft, FiArrowRight, FiBookOpen, FiCheck, FiFileText, FiMapPin, FiSearch, FiShield, FiUpload, FiUser, FiLogOut } from 'react-icons/fi';
import { Logo } from '../../components/Logo';
import { EmptyState } from '../../components/EmptyState';
import { ApexLoader } from '../../components/ApexLoader';
import applicantPortalService, { applicantApiError } from '../../services/applicantPortalService';
import { useDebouncedValue } from '../../hooks/useDebouncedValue';
import './admissions.css';
import { PrivacyNotice, PrivacyFooterLinks } from '../../components/PrivacyNotice';
import { privacyPageUrl } from '../../utils/privacyLinks';

const statusLabels = {
  draft: 'Draft', pending: 'Submitted', under_review: 'In review', info_requested: 'Action needed',
  approved: 'Accepted', waitlisted: 'Waitlisted', rejected: 'Declined', withdrawn: 'Withdrawn', admitted: 'Enrolled',
};

function ApplicantShell({ children }) {
  const navigate = useNavigate();
  const [hasSession, setHasSession] = useState(applicantPortalService.hasSession());
  const logout = async () => {
    await applicantPortalService.logout();
    setHasSession(false);
    navigate('/apply');
  };
  useEffect(() => {
    const onExpired = () => setHasSession(false);
    window.addEventListener('storage', onExpired);
    return () => window.removeEventListener('storage', onExpired);
  }, []);
  return (
    <div className="applicant-shell">
      <header className="applicant-header">
        <Link to="/" className="applicant-brand" aria-label="Apex Hub home"><Logo size={36} showText={false} /><span>Apex Hub</span></Link>
        <nav className="applicant-nav" aria-label="Applicant navigation">
          <Link to="/apply">Find a school</Link>
          {hasSession ? (
            <>
              <Link to="/apply/applications">My applications</Link>
              <button type="button" className="applicant-link-button" onClick={logout}><FiLogOut /> Sign out</button>
            </>
          ) : <Link className="applicant-nav-cta" to="/apply/sign-in">Applicant sign in</Link>}
        </nav>
      </header>
      <main className="applicant-main">{children}</main>
      <footer className="applicant-footer"><FiShield /> Your application is routed to the school and campus shown. Its authorized admissions team reviews it. <PrivacyFooterLinks className="mt-2" /></footer>
    </div>
  );
}

function SchoolDirectoryPage() {
  const [search, setSearch] = useState('');
  const [city, setCity] = useState('');
  const debouncedSearch = useDebouncedValue(search.trim());
  const debouncedCity = useDebouncedValue(city.trim());
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['applicant-schools', debouncedSearch, debouncedCity],
    queryFn: ({ signal }) => applicantPortalService.schools(
      { search: debouncedSearch, city: debouncedCity },
      { signal },
    ),
    staleTime: 30000,
  });
  const schools = data?.schools || [];
  return (
    <ApplicantShell>
      <section className="applicant-hero">
        <p className="applicant-eyebrow">Apex Hub admissions</p>
        <h1>Find the right school for your learner</h1>
        <p>Explore participating schools, compare open admission opportunities, and apply with one verified guardian email.</p>
        <form className="applicant-search" onSubmit={(event) => event.preventDefault()}>
          <label className="applicant-search-field"><FiSearch aria-hidden="true" /><span className="visually-hidden">Search schools</span>
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="School name or location" />
          </label>
          <label className="applicant-search-field applicant-search-city"><FiMapPin aria-hidden="true" /><span className="visually-hidden">City</span>
            <input value={city} onChange={(event) => setCity(event.target.value)} placeholder="City" />
          </label>
        </form>
      </section>

      <section className="applicant-results" aria-live="polite">
        <div className="applicant-section-heading">
          <div><h2>Participating schools</h2><p>{data?.count ?? 0} schools with open applications</p></div>
        </div>
        {isLoading && <div className="applicant-loading"><ApexLoader label="Finding schools…" /></div>}
        {isError && <div className="alert alert-danger">Schools could not be loaded. <button className="btn btn-link p-0" onClick={() => refetch()}>Try again</button></div>}
        {!isLoading && !isError && schools.length === 0 && (
          <EmptyState icon={FiSearch} title="No schools found" description="Try another school name or city, or check back for new admissions." />
        )}
        <div className="applicant-school-grid">
          {schools.map((school) => (
            <article className="applicant-school-card" key={school.id}>
              <div className="applicant-school-brand-row">
                {school.logo ? <img className="applicant-school-logo" src={school.logo} alt="" /> : <div className="applicant-school-logo-placeholder"><FiBookOpen /></div>}
                <div><h3>{school.name}</h3><p><FiMapPin /> {[school.city, school.country].filter(Boolean).join(', ') || 'Location available on school profile'}</p></div>
              </div>
              {school.tagline && <p className="applicant-school-tagline">{school.tagline}</p>}
              <div className="applicant-school-card-bottom">
                <span>{school.opportunities.length} open {school.opportunities.length === 1 ? 'opportunity' : 'opportunities'}</span>
                <Link to={`/apply/schools/${school.slug}`} className="applicant-text-link">View school <FiArrowRight /></Link>
              </div>
            </article>
          ))}
        </div>
      </section>
    </ApplicantShell>
  );
}

function OpportunityCard({ opportunity, schoolSlug }) {
  const navigate = useNavigate();
  const [campus, setCampus] = useState(opportunity.campuses?.length === 1 ? opportunity.campuses[0].id : '');
  const [error, setError] = useState('');
  const [starting, setStarting] = useState(false);
  const start = async () => {
    setError('');
    if (opportunity.campuses?.length > 0 && !campus) {
      setError('Choose a campus to continue.');
      return;
    }
    const next = `/apply/schools/${schoolSlug}?vacancy=${encodeURIComponent(opportunity.id)}&campus=${encodeURIComponent(campus)}`;
    if (!applicantPortalService.hasSession()) {
      navigate(`/apply/sign-in?next=${encodeURIComponent(next)}`);
      return;
    }
    setStarting(true);
    try {
      const application = await applicantPortalService.createApplication(opportunity.id, campus || null);
      navigate(`/apply/applications/${application.id}`);
    } catch (err) {
      setError(applicantApiError(err));
      setStarting(false);
    }
  };
  return (
    <article className="applicant-opportunity-card">
      <div className="d-flex justify-content-between align-items-start gap-2">
        <div><p className="applicant-eyebrow mb-1">{opportunity.intake_name || 'Open intake'}</p><h3>{opportunity.title}</h3></div>
        <span className="applicant-seat-pill">{opportunity.remaining_openings} places</span>
      </div>
      {opportunity.school_class_name && <p className="mb-2"><FiBookOpen /> {opportunity.school_class_name}</p>}
      {opportunity.grade_levels && <p className="mb-2">Entry levels: {opportunity.grade_levels}</p>}
      {opportunity.description && <p className="applicant-muted">{opportunity.description}</p>}
      {opportunity.application_deadline && <p className="small applicant-muted">Apply by {opportunity.application_deadline}</p>}
      {opportunity.campuses?.length > 1 && (
        <label className="form-label mt-2">Choose campus
          <select className="form-select" value={campus} onChange={(event) => setCampus(event.target.value)}>
            <option value="">Select a campus</option>
            {opportunity.campuses.map((item) => <option key={item.id} value={item.id}>{item.name}{item.city ? ` · ${item.city}` : ''}</option>)}
          </select>
        </label>
      )}
      {opportunity.campuses?.length === 1 && <p className="small applicant-muted mt-3"><FiMapPin /> {opportunity.campuses[0].name}{opportunity.campuses[0].city ? ` · ${opportunity.campuses[0].city}` : ''}</p>}
      {error && <div className="text-danger small mt-2" role="alert">{error}</div>}
      <button type="button" className="btn btn-primary w-100 mt-3" disabled={starting} onClick={start}>
        {starting ? 'Opening application…' : 'Start application'} <FiArrowRight />
      </button>
    </article>
  );
}

function SchoolDetailPage() {
  const { pathname } = useLocation();
  const slug = pathname.split('/').filter(Boolean).at(-1);
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const autoStartRef = useRef('');
  const { data, isLoading, isError } = useQuery({
    queryKey: ['applicant-school', slug], queryFn: () => applicantPortalService.school(slug),
  });
  const school = data?.school;
  const requestedVacancy = searchParams.get('vacancy');
  const requestedCampus = searchParams.get('campus');
  useEffect(() => {
    const key = `${requestedVacancy}:${requestedCampus}`;
    if (!requestedVacancy || !applicantPortalService.hasSession() || autoStartRef.current === key) return;
    autoStartRef.current = key;
    applicantPortalService.createApplication(requestedVacancy, requestedCampus || null)
      .then((application) => navigate(`/apply/applications/${application.id}`, { replace: true }))
      .catch(() => { autoStartRef.current = ''; });
  }, [requestedVacancy, requestedCampus, navigate]);
  if (isLoading) return <ApplicantShell><div className="applicant-loading"><ApexLoader label="Loading school…" /></div></ApplicantShell>;
  if (isError || !school) return <ApplicantShell><div className="alert alert-danger">This school could not be found or is no longer accepting applications. <Link to="/apply">Browse schools</Link></div></ApplicantShell>;
  return (
    <ApplicantShell>
      <Link to="/apply" className="applicant-back-link"><FiArrowLeft /> All schools</Link>
      <section className="applicant-school-profile">
        <div className="applicant-profile-title">
          {school.logo ? <img className="applicant-school-logo applicant-profile-logo" src={school.logo} alt="" /> : <div className="applicant-school-logo-placeholder applicant-profile-logo"><FiBookOpen /></div>}
          <div><p className="applicant-eyebrow">Participating school</p><h1>{school.name}</h1><p><FiMapPin /> {[school.city, school.country].filter(Boolean).join(', ')}</p></div>
        </div>
        {school.tagline && <p className="applicant-profile-tagline">{school.tagline}</p>}
        {school.address && <p className="applicant-muted">{school.address}</p>}
        {school.website && <a href={school.website} target="_blank" rel="noreferrer" className="applicant-text-link">School website <FiArrowRight /></a>}
        {school.campuses?.length > 0 && (
          <div className="applicant-campus-list"><h2>Campuses</h2>{school.campuses.map((campus) => <span key={campus.id}><FiMapPin /> {campus.name}{campus.city ? ` · ${campus.city}` : ''}{campus.is_main ? ' · Main campus' : ''}</span>)}</div>
        )}
      </section>
      <section className="applicant-results">
        <div className="applicant-section-heading"><div><h2>Open admission opportunities</h2><p>Review the entry level and requirements before starting.</p></div></div>
        <div className="applicant-opportunity-grid">
          {school.opportunities.map((opportunity) => <OpportunityCard key={opportunity.id} opportunity={opportunity} schoolSlug={school.slug} />)}
        </div>
      </section>
    </ApplicantShell>
  );
}

function SignInPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const attemptedCodeRef = useRef('');
  const verifyingRef = useRef(false);
  const next = params.get('next') || '/apply/applications';
  const requestCode = async (event) => {
    event.preventDefault(); setBusy(true); setError(''); setMessage('');
    try {
      const result = await applicantPortalService.requestCode(email.trim());
      setSent(true); setMessage(result.message || 'If the address can receive mail, a sign-in code has been sent.');
    } catch (err) { setError(applicantApiError(err)); }
    finally { setBusy(false); }
  };
  const verifyCode = useCallback(async (candidate) => {
    if (!sent || candidate.length !== 6 || verifyingRef.current || attemptedCodeRef.current === candidate) return;
    attemptedCodeRef.current = candidate;
    verifyingRef.current = true;
    setVerifying(true);
    setError('');
    try {
      await applicantPortalService.verifyCode(email.trim(), candidate);
      navigate(next.startsWith('/apply') ? next : '/apply/applications', { replace: true });
    } catch (err) { setError(applicantApiError(err)); }
    finally {
      verifyingRef.current = false;
      setVerifying(false);
    }
  }, [email, navigate, next, sent]);

  useEffect(() => {
    if (sent && code.length === 6) verifyCode(code);
  }, [code, sent, verifyCode]);

  const retryCodeVerification = () => {
    attemptedCodeRef.current = '';
    verifyCode(code);
  };
  return (
    <ApplicantShell>
      <section className="applicant-auth-card">
        <div className="applicant-auth-icon"><FiUser /></div>
        <p className="applicant-eyebrow">Guardian account</p>
        <h1>{sent ? 'Check your email' : 'Sign in to continue'}</h1>
        <p className="applicant-muted">Use a one-time code sent to your email. You can use the same account to manage applications to different schools.</p>
        {!sent ? (
          <form onSubmit={requestCode}>
            <label className="form-label" htmlFor="applicant-email">Email address</label>
            <input id="applicant-email" type="email" autoComplete="email" className="form-control form-control-lg" required value={email} onChange={(event) => setEmail(event.target.value)} />
            <button className="btn btn-primary btn-lg w-100 mt-3" disabled={busy}>{busy ? 'Sending code…' : 'Email me a sign-in code'}</button>
          </form>
        ) : (
          <form onSubmit={(event) => { event.preventDefault(); if (error) retryCodeVerification(); }}>
            <p className="applicant-code-destination">Code sent to <strong>{email}</strong></p>
            <label className="form-label" htmlFor="applicant-code">6-digit code</label>
            <input id="applicant-code" type="text" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} className="form-control form-control-lg applicant-code-input" required value={code} disabled={verifying} aria-describedby="applicant-code-help" onChange={(event) => { const value = event.target.value.replace(/\D/g, '').slice(0, 6); setCode(value); setError(''); if (value.length < 6) attemptedCodeRef.current = ''; }} />
            <div id="applicant-code-help" className="small text-muted mt-2" role="status" aria-live="polite">
              {verifying ? 'Verifying code…' : 'Verification starts automatically when all 6 digits are entered.'}
            </div>
            {error && <div className="alert alert-danger mt-3 mb-0" role="alert">{error}</div>}
            {error && code.length === 6 && <button type="button" className="btn btn-outline-primary w-100 mt-3" onClick={retryCodeVerification} disabled={verifying}>Try verification again</button>}
            <button type="button" className="btn btn-link w-100 mt-2" disabled={verifying} onClick={() => { setSent(false); setCode(''); setMessage(''); setError(''); attemptedCodeRef.current = ''; }}>Use another email</button>
          </form>
        )}
        {message && <div className="alert alert-info mt-3 mb-0" role="status">{message}</div>}
        {!sent && error && <div className="alert alert-danger mt-3 mb-0" role="alert">{error}</div>}
      </section>
    </ApplicantShell>
  );
}

function ApplicationDashboardPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [notice, setNotice] = useState('');
  const { data, isLoading, isError } = useQuery({
    queryKey: ['applicant-applications'], queryFn: applicantPortalService.applications,
    enabled: applicantPortalService.hasSession(),
  });
  const withdraw = useMutation({
    mutationFn: applicantPortalService.withdrawApplication,
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['applicant-applications'] }); setNotice('Application withdrawn.'); },
    onError: (error) => setNotice(applicantApiError(error)),
  });
  if (!applicantPortalService.hasSession()) return <ApplicantShell><EmptyState icon={FiUser} title="Sign in to view your applications" action={<Link className="btn btn-primary" to="/apply/sign-in">Applicant sign in</Link>} /></ApplicantShell>;
  const applications = data?.results || data || [];
  return (
    <ApplicantShell>
      <div className="applicant-page-heading"><div><p className="applicant-eyebrow">Applicant dashboard</p><h1>My applications</h1><p className="applicant-muted">Track each school application and respond to requests for information.</p></div><Link to="/apply" className="btn btn-outline-primary">Find another school</Link></div>
      {notice && <div className="alert alert-info" role="status">{notice}</div>}
      {isLoading && <div className="applicant-loading"><ApexLoader label="Loading applications…" /></div>}
      {isError && <div className="alert alert-danger">Applications could not be loaded. Please sign in again if your session expired.</div>}
      {!isLoading && !isError && applications.length === 0 && <EmptyState icon={FiFileText} title="No applications yet" description="Choose a school to start an application. Your saved drafts will appear here." action={<Link className="btn btn-primary" to="/apply">Find a school</Link>} />}
      <div className="applicant-application-list">
        {applications.map((application) => (
          <article className="applicant-application-card" key={application.id}>
            <div className="applicant-application-card-main">
              <p className="applicant-eyebrow">{application.school_name}</p>
              <h2>{application.vacancy_title || 'School application'}</h2>
              {application.campus_name && <p className="applicant-muted"><FiMapPin /> {application.campus_name}</p>}
              <p className="small applicant-muted">Last updated {new Date(application.updated_at).toLocaleDateString()}</p>
            </div>
            <div className="applicant-application-card-actions">
              <span className={`applicant-status applicant-status-${application.status}`}>{statusLabels[application.status] || application.status}</span>
              <Link className="btn btn-outline-primary" to={`/apply/applications/${application.id}`}>{application.status === 'draft' || application.status === 'info_requested' ? 'Continue' : 'View status'} <FiArrowRight /></Link>
              {['draft', 'pending', 'under_review', 'info_requested', 'waitlisted'].includes(application.status) && (
                <button className="btn btn-link text-danger" disabled={withdraw.isPending} onClick={() => {
                  if (window.confirm('Withdraw this school application?')) withdraw.mutate(application.id);
                }}>Withdraw</button>
              )}
            </div>
          </article>
        ))}
      </div>
    </ApplicantShell>
  );
}

const STANDARD_FIELDS = [
  { name: 'first_name', label: 'Learner first name', required: true },
  { name: 'middle_name', label: 'Learner middle name' },
  { name: 'last_name', label: 'Learner last name', required: true },
  { name: 'date_of_birth', label: 'Date of birth', type: 'date', required: true },
  { name: 'gender', label: 'Gender', type: 'select', required: true, options: ['male', 'female', 'other'] },
  { name: 'email', label: 'Learner email', type: 'email' },
  { name: 'phone', label: 'Learner phone', type: 'phone' },
  { name: 'address', label: 'Home address', type: 'textarea' },
  { name: 'parent_name', label: 'Parent or guardian full name', required: true },
  { name: 'parent_phone', label: 'Parent or guardian phone', type: 'phone', required: true },
  { name: 'parent_relationship', label: 'Relationship to learner', type: 'select', options: ['father', 'mother', 'guardian', 'sponsor', 'other'] },
  { name: 'grade_applied', label: 'Entry class or grade', required: true },
  { name: 'previous_school', label: 'Previous school' },
];

function FormField({ definition, value, onChange, disabled, error }) {
  const id = `application-${definition.name || definition.key}`;
  const type = definition.type || 'text';
  if (type === 'checkbox') return (
    <div className="form-check applicant-form-check">
      <input id={id} className="form-check-input" type="checkbox" checked={Boolean(value)} disabled={disabled} onChange={(event) => onChange(event.target.checked)} />
      <label className="form-check-label" htmlFor={id}>{definition.label}{definition.required && <span className="text-danger"> *</span>}</label>
      {definition.help_text && <small className="form-text d-block">{definition.help_text}</small>}
      {error && <small className="text-danger d-block">{error}</small>}
    </div>
  );
  const isSelect = type === 'select';
  const inputType = ['date', 'email', 'number'].includes(type) ? type : 'text';
  const common = { id, className: `form-control${error ? ' is-invalid' : ''}`, disabled, value: value ?? '', onChange: (event) => onChange(event.target.value) };
  return (
    <div className="applicant-form-field">
      <label className="form-label" htmlFor={id}>{definition.label}{definition.required && <span className="text-danger"> *</span>}</label>
      {type === 'textarea' ? <textarea {...common} rows={3} /> : isSelect ? (
        <select {...common} className={`form-select${error ? ' is-invalid' : ''}`}>
          <option value="">Choose an option</option>{(definition.options || []).map((option) => <option key={option} value={option}>{option.replaceAll('_', ' ')}</option>)}
        </select>
      ) : <input {...common} type={inputType} inputMode={type === 'phone' ? 'tel' : undefined} />}
      {definition.help_text && <small className="form-text">{definition.help_text}</small>}
      {error && <small className="text-danger d-block">{error}</small>}
    </div>
  );
}

function ApplicationFormPage() {
  const { pathname } = useLocation();
  const applicationId = pathname.split('/').filter(Boolean).at(-1);
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [draft, setDraft] = useState(null);
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState('');
  const [busyFile, setBusyFile] = useState('');
  const enabled = applicantPortalService.hasSession();
  const { data, isLoading, isError } = useQuery({
    queryKey: ['applicant-application', applicationId],
    queryFn: () => applicantPortalService.application(applicationId), enabled: Boolean(applicationId && enabled),
  });
  useEffect(() => { if (data) { setDraft(data); setErrors({}); } }, [data]);
  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['applicant-application', applicationId] });
    queryClient.invalidateQueries({ queryKey: ['applicant-applications'] });
  };
  const save = useMutation({
    mutationFn: (payload) => applicantPortalService.saveApplication(applicationId, payload),
    onSuccess: (result) => { setDraft(result); setNotice('Draft saved.'); setErrors({}); refresh(); },
    onError: (error) => setNotice(applicantApiError(error)),
  });
  const submit = useMutation({
    mutationFn: () => applicantPortalService.submitApplication(applicationId),
    onSuccess: (result) => { setDraft(result); setErrors({}); setNotice(result.message || 'Application submitted.'); refresh(); },
    onError: (error) => {
      setNotice(applicantApiError(error));
      setErrors(error.response?.data?.errors || {});
    },
  });
  const upload = async (category, file) => {
    if (!file) return;
    setBusyFile(category); setNotice('');
    try { await applicantPortalService.uploadDocument(applicationId, category, file); setNotice('Document uploaded.'); refresh(); }
    catch (error) { setNotice(applicantApiError(error)); }
    finally { setBusyFile(''); }
  };
  const download = async (fileRecord) => {
    try {
      const blob = await applicantPortalService.downloadDocument(fileRecord.id);
      const url = URL.createObjectURL(blob);
      const anchor = window.document.createElement('a');
      anchor.href = url; anchor.download = fileRecord.name; anchor.click(); URL.revokeObjectURL(url);
    } catch (error) { setNotice(applicantApiError(error)); }
  };
  if (!enabled) return <ApplicantShell><EmptyState icon={FiUser} title="Sign in to open this application" action={<Link className="btn btn-primary" to="/apply/sign-in">Applicant sign in</Link>} /></ApplicantShell>;
  if (isError) return <ApplicantShell><div className="alert alert-danger">Application could not be loaded. <Link to="/apply/applications">Return to your applications</Link></div></ApplicantShell>;
  if (isLoading || !draft) return <ApplicantShell><div className="applicant-loading"><ApexLoader label="Loading application…" /></div></ApplicantShell>;
  const editable = ['draft', 'info_requested'].includes(draft.status);
  const customFields = draft.form_fields || [];
  const customErrors = Object.fromEntries(Object.entries(errors).map(([key, value]) => [key.replace(/^answers\./, ''), value]));
  const setField = (name, value) => setDraft((current) => ({ ...current, [name]: value }));
  const setAnswer = (key, value) => setDraft((current) => ({ ...current, answers: { ...(current.answers || {}), [key]: value } }));
  const basePayload = Object.fromEntries([...STANDARD_FIELDS.map((field) => field.name), 'answers'].map((key) => [key, key === 'date_of_birth' && !draft[key] ? null : draft[key] ?? (key === 'answers' ? {} : '')]));
  const applicationErrors = Object.entries(errors).filter(([key]) => !key.startsWith('answers.') && !key.startsWith('document.'));
  return (
    <ApplicantShell>
      <Link to="/apply/applications" className="applicant-back-link"><FiArrowLeft /> My applications</Link>
      <div className="applicant-form-layout">
        <div className="applicant-form-main">
          <div className="applicant-form-heading">
            <p className="applicant-eyebrow">{draft.school_name}</p><h1>{draft.status === 'draft' ? 'Learner application' : 'Application status'}</h1>
            <p className="applicant-muted">{draft.vacancy_title}{draft.campus_name ? ` · ${draft.campus_name}` : ''}</p>
            <span className={`applicant-status applicant-status-${draft.status}`}>{statusLabels[draft.status] || draft.status}</span>
          </div>
          {notice && <div className={`alert ${Object.keys(errors).length ? 'alert-warning' : 'alert-info'}`} role="status">{notice}</div>}
          {applicationErrors.map(([key, value]) => <div className="text-danger small" key={key}>{value}</div>)}
          {editable ? (
            <>
              <section className="applicant-form-section"><h2>Learner information</h2><div className="applicant-form-grid">
                {STANDARD_FIELDS.slice(0, 8).map((field) => <FormField key={field.name} definition={field} value={draft[field.name]} disabled={!editable} error={errors[field.name]} onChange={(value) => setField(field.name, value)} />)}
              </div></section>
              <section className="applicant-form-section"><h2>Parent or guardian</h2><p className="applicant-muted">Updates about this application will be sent to your verified email: <strong>{draft.parent_email}</strong></p><div className="applicant-form-grid">
                {STANDARD_FIELDS.slice(8).map((field) => {
                  const definition = field.name === 'grade_applied' && draft.eligible_grade_levels?.length
                    ? { ...field, type: 'select', options: draft.eligible_grade_levels }
                    : field;
                  return <FormField key={field.name} definition={definition} value={draft[field.name]} disabled={!editable} error={errors[field.name]} onChange={(value) => setField(field.name, value)} />;
                })}
              </div></section>
              {customFields.length > 0 && <section className="applicant-form-section"><h2>School questions</h2><div className="applicant-form-grid">
                {customFields.map((field) => <FormField key={field.key} definition={field} value={draft.answers?.[field.key]} disabled={!editable} error={customErrors[field.key] || errors[`answers.${field.key}`]} onChange={(value) => setAnswer(field.key, value)} />)}
              </div></section>}
              {(draft.required_documents || []).length > 0 && <section className="applicant-form-section"><h2>Required documents</h2><p className="applicant-muted">Accepted files: PDF, JPEG, or PNG. Maximum {10} MB per file.</p>
                {(draft.required_documents || []).map((requirement) => {
                  const files = (draft.documents || []).filter((item) => item.category === requirement.key);
                  return <div className="applicant-document-row" key={requirement.key}>
                    <div><strong>{requirement.label}{requirement.required && <span className="text-danger"> *</span>}</strong>
                      {files.map((file) => <div className="small applicant-muted mt-1" key={file.id}><button className="applicant-file-link" type="button" onClick={() => download(file)}>{file.name}</button> · {file.status}</div>)}
                      {errors[`document.${requirement.key}`] && <small className="text-danger d-block">{errors[`document.${requirement.key}`]}</small>}
                    </div>
                    <label className="btn btn-outline-primary btn-sm"><FiUpload /> {busyFile === requirement.key ? 'Uploading…' : 'Upload'}
                      <input type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" hidden disabled={Boolean(busyFile)} onChange={(event) => { upload(requirement.key, event.target.files?.[0]); event.target.value = ''; }} />
                    </label>
                  </div>;
                })}
              </section>}
              <PrivacyNotice className="mt-3">Your application data is handled by Apex Hub to provide the admissions service and made available to the school and campus shown for its admissions process. Review the <a href={privacyPageUrl()}>Apex Hub Privacy Policy</a>.</PrivacyNotice>
              <div className="applicant-form-actions">
                <button className="btn btn-outline-primary" disabled={save.isPending || busyFile} onClick={() => save.mutate(basePayload)}>{save.isPending ? 'Saving…' : 'Save draft'}</button>
                <button className="btn btn-primary" disabled={save.isPending || submit.isPending || busyFile} onClick={async () => {
                  try { await applicantPortalService.saveApplication(applicationId, basePayload); await queryClient.invalidateQueries({ queryKey: ['applicant-application', applicationId] }); submit.mutate(); }
                  catch (error) { setNotice(applicantApiError(error)); }
                }}>{submit.isPending ? 'Submitting…' : 'Submit application'} <FiArrowRight /></button>
              </div>
            </>
          ) : (
            <>
              {draft.status === 'info_requested' && <div className="alert alert-warning"><strong>The school needs more information.</strong><br />Review the message below, update the requested fields or documents, and submit again.</div>}
              <section className="applicant-form-section"><h2>Application timeline</h2>
                {(draft.events || []).length === 0 && <p className="applicant-muted">Your submitted application is waiting for the school.</p>}
                <div className="applicant-timeline">{(draft.events || []).map((event, index) => <div className="applicant-timeline-item" key={`${event.created_at}-${index}`}><span className="applicant-timeline-dot" /><div><strong>{statusLabels[event.status] || event.action.replaceAll('_', ' ')}</strong><p>{event.message}</p><small>{new Date(event.created_at).toLocaleString()}</small></div></div>)}</div>
              </section>
              <section className="applicant-form-section"><h2>Documents</h2>{(draft.documents || []).length ? draft.documents.map((file) => <div className="applicant-document-row" key={file.id}><span><FiFileText /> {file.name} <small className="applicant-muted">· {file.status}</small></span><button className="btn btn-outline-primary btn-sm" onClick={() => download(file)}>Download</button></div>) : <p className="applicant-muted">No documents uploaded.</p>}</section>
            </>
          )}
        </div>
        <aside className="applicant-form-aside">
          <div className="applicant-aside-card"><span className="applicant-aside-icon"><FiShield /></span><h2>Your privacy</h2><p>The selected school’s admissions team reviews your application. Apex Hub hosts the service and may process information to operate it. See our <a href={privacyPageUrl()}>Privacy Policy</a>.</p></div>
          <div className="applicant-aside-card"><span className="applicant-aside-icon"><FiCheck /></span><h2>Save as you go</h2><p>Your draft stays attached to your verified email so you can return later.</p></div>
        </aside>
      </div>
    </ApplicantShell>
  );
}

export default function AdmissionPortal() {
  const location = useLocation();
  const path = location.pathname;
  if (path === '/apply/sign-in') return <SignInPage />;
  if (path === '/apply/applications') return <ApplicationDashboardPage />;
  if (/^\/apply\/applications\/[^/]+$/.test(path)) return <ApplicationFormPage />;
  if (/^\/apply\/schools\/[^/]+$/.test(path)) return <SchoolDetailPage />;
  return <SchoolDirectoryPage />;
}
