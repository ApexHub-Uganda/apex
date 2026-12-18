import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FiPlus, FiGlobe, FiCalendar, FiSettings } from 'react-icons/fi';
import { admissionConfigurationService, admissionFormVersionsService, admissionIntakesService, academicYearsService, campusesService, admissionVacanciesService } from '../../services/moduleService';
import { ApexLoader } from '../../components/ApexLoader';
import { EmptyState } from '../../components/EmptyState';
import PageHeader from '../../components/PageHeader';
import { usePermissions } from '../../hooks/usePermissions';
import './admissions-admin.css';

const dateValue = (value) => value ? new Date(value).toLocaleDateString() : 'No date set';

export default function AdmissionConfiguration() {
  const client = useQueryClient();
  const { isSchoolAdmin, canWriteFeature, canReadFeature } = usePermissions();
  const canManageAdmissions = isSchoolAdmin || canWriteFeature('admission_setup');
  const canReadVacancies = isSchoolAdmin || canReadFeature('admission_vacancies');
  const canManageVacancies = isSchoolAdmin || canWriteFeature('admission_vacancies');
  const [notice, setNotice] = useState('');
  const [intake, setIntake] = useState({ name: '', academic_year: '', opens_at: '', closes_at: '', campuses: [] });
  const [vacancy, setVacancy] = useState({ title: '', grade_levels: '', admission_intake: '', campuses: [], openings_count: 10, description: '' });
  const [field, setField] = useState({ label: '', type: 'text', required: false, options: '' });
  const [formFields, setFormFields] = useState([{ key: 'learner_statement', label: 'Why would you like to join this school?', type: 'textarea', required: false }]);
  const [documents, setDocuments] = useState([{ key: 'birth_certificate', label: 'Birth certificate', required: true }]);
  const [eligibility, setEligibility] = useState({ minimum_age: '', maximum_age: '', previous_school_required: false });
  const [formVacancy, setFormVacancy] = useState('');
  const [config, setConfig] = useState(null);
  const cfg = useQuery({ queryKey: ['admission-configuration'], queryFn: admissionConfigurationService.get });
  const years = useQuery({ queryKey: ['admission-academic-years'], queryFn: () => academicYearsService.list({ page_size: 100 }) });
  const campusQuery = useQuery({ queryKey: ['admission-campuses'], queryFn: () => campusesService.list({ page_size: 100 }) });
  const intakes = useQuery({ queryKey: ['admission-intakes'], queryFn: () => admissionIntakesService.list({ page_size: 100 }) });
  const vacancies = useQuery({ queryKey: ['admission-vacancies'], queryFn: () => admissionVacanciesService.list({ page_size: 100 }), enabled: canReadVacancies });
  const saveDirectory = useMutation({ mutationFn: (enabled) => admissionConfigurationService.update({ admissions_directory_enabled: enabled }), onSuccess: (value) => { setConfig(value); setNotice('School directory setting saved.'); }, onError: () => setNotice('Could not save directory settings.') });
  const createIntake = useMutation({
    mutationFn: () => admissionIntakesService.create({ ...intake, opens_at: intake.opens_at ? new Date(intake.opens_at).toISOString() : null, closes_at: intake.closes_at ? new Date(intake.closes_at).toISOString() : null, status: 'open' }),
    onSuccess: () => { setIntake({ name: '', academic_year: '', opens_at: '', closes_at: '', campuses: [] }); setNotice('Admission period created.'); client.invalidateQueries({ queryKey: ['admission-intakes'] }); },
    onError: (error) => setNotice(error.response?.data?.message || 'Could not create admission period.'),
  });
  const createVacancy = useMutation({
    mutationFn: () => admissionVacanciesService.create({ ...vacancy, admission_intake: vacancy.admission_intake || null, is_active: true, is_published: false }),
    onSuccess: () => { setVacancy({ title: '', grade_levels: '', admission_intake: '', campuses: [], openings_count: 10, description: '' }); setNotice('Opportunity created. Configure and publish its application form below.'); client.invalidateQueries({ queryKey: ['admission-vacancies'] }); },
    onError: (error) => setNotice(error.response?.data?.message || 'Could not create admission opportunity.'),
  });
  const createForm = useMutation({
    mutationFn: async () => {
      const form = await admissionFormVersionsService.create({ vacancy: formVacancy, fields: formFields, required_documents: documents, eligibility_rules: { minimum_age: eligibility.minimum_age || null, maximum_age: eligibility.maximum_age || null, previous_school_required: eligibility.previous_school_required } });
      await admissionFormVersionsService.publish(form.id);
      const row = (vacancies.data || []).find((item) => item.id === formVacancy);
      if (row && !row.is_published) await admissionVacanciesService.publish(row.id);
      return form;
    },
    onSuccess: () => { setNotice('Application form published. The opportunity is now eligible for the public directory.'); client.invalidateQueries({ queryKey: ['admission-vacancies'] }); client.invalidateQueries({ queryKey: ['admission-form-versions'] }); },
    onError: (error) => setNotice(error.response?.data?.message || error.response?.data?.form?.[0] || 'Could not publish the application form.'),
  });
  useEffect(() => { if (cfg.data && config === null) setConfig(cfg.data); }, [cfg.data, config]);
  const campusOptions = campusQuery.data || [];
  const toggleCampus = (list, setList, id) => setList(list.includes(id) ? list.filter((v) => v !== id) : [...list, id]);
  const addField = () => {
    const key = field.label.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
    if (!key || formFields.some((item) => item.key === key)) return;
    setFormFields([...formFields, { key, label: field.label.trim(), type: field.type, required: field.required, ...(field.type === 'select' ? { options: field.options.split(',').map((v) => v.trim()).filter(Boolean) } : {}) }]);
    setField({ label: '', type: 'text', required: false, options: '' });
  };
  const addDocument = () => {
    const key = window.prompt('Document key (letters and underscores)');
    const label = window.prompt('Document name shown to applicants');
    if (!key || !label) return;
    setDocuments([...documents, { key: key.toLowerCase().replace(/[^a-z0-9]+/g, '_'), label: label.trim(), required: true }]);
  };
  const loading = cfg.isLoading || years.isLoading || campusQuery.isLoading || intakes.isLoading || vacancies.isLoading;
  if (loading) return <div className="container-fluid py-4"><ApexLoader label="Loading admission settings…" /></div>;
  return <div className="container-fluid py-3 admission-admin-page">
    <PageHeader title="Admission setup" subtitle="Manage directory visibility, admission periods, campuses, and school-specific application forms." />
    {notice && <div className="alert alert-info" role="status">{notice}</div>}
    <section className="card border-0 shadow-sm mb-4"><div className="card-body d-flex justify-content-between align-items-center flex-wrap gap-3"><div><h2 className="h5 mb-1"><FiGlobe /> Public school directory</h2><p className="text-muted mb-0">Your school appears publicly only when verified, active, and at least one live opportunity has an open period and published form.</p></div><div className="form-check form-switch"><input className="form-check-input" type="checkbox" id="directory-opt-in" disabled={!canManageAdmissions || saveDirectory.isPending} checked={Boolean(config?.admissions_directory_enabled)} onChange={(e) => { const enabled = e.target.checked; setConfig({ ...config, admissions_directory_enabled: enabled }); saveDirectory.mutate(enabled); }} /><label className="form-check-label" htmlFor="directory-opt-in">List school publicly</label></div></div></section>
    <div className="row g-4">
      <div className="col-xl-6"><section className="card border-0 shadow-sm h-100"><div className="card-body"><h2 className="h5"><FiCalendar /> Admission periods</h2><p className="text-muted small">Periods are scoped to your school; select campuses where applications are available.</p>{canManageAdmissions && <form onSubmit={(e) => { e.preventDefault(); createIntake.mutate(); }} className="row g-2">
        <div className="col-12"><input className="form-control" required placeholder="Period name (e.g. 2027 intake)" value={intake.name} onChange={(e) => setIntake({ ...intake, name: e.target.value })} /></div>
        <div className="col-12"><select className="form-select" required value={intake.academic_year} onChange={(e) => setIntake({ ...intake, academic_year: e.target.value })}><option value="">Academic year</option>{(years.data || []).map((year) => <option key={year.id} value={year.id}>{year.name}</option>)}</select></div>
        <div className="col-md-6"><label className="form-label small">Opens</label><input type="datetime-local" className="form-control" value={intake.opens_at} onChange={(e) => setIntake({ ...intake, opens_at: e.target.value })} /></div><div className="col-md-6"><label className="form-label small">Closes</label><input type="datetime-local" className="form-control" value={intake.closes_at} onChange={(e) => setIntake({ ...intake, closes_at: e.target.value })} /></div>
        <div className="col-12"><label className="form-label small">Participating campuses</label><div className="d-flex flex-wrap gap-3">{campusOptions.map((c) => <label className="form-check" key={c.id}><input className="form-check-input" type="checkbox" checked={intake.campuses.includes(c.id)} onChange={() => toggleCampus(intake.campuses, (campuses) => setIntake({ ...intake, campuses }), c.id)} /><span className="form-check-label">{c.name}</span></label>)}</div><small className="text-muted">Leave blank to use all active school campuses.</small></div>
        <div className="col-12"><button className="btn btn-primary" disabled={createIntake.isPending || !intake.academic_year}><FiPlus /> Create open period</button></div>
      </form>}<hr />{(intakes.data || []).map((item) => <div className="d-flex justify-content-between border-bottom py-2" key={item.id}><span><strong>{item.name}</strong><small className="d-block text-muted">{item.academic_year_name || (years.data || []).find((y) => y.id === item.academic_year)?.name} · {labelStatus(item.status)}</small></span><small>{dateValue(item.opens_at)} – {dateValue(item.closes_at)}</small></div>)}</div></section></div>
      {canReadVacancies && <div className="col-xl-6"><section className="card border-0 shadow-sm h-100"><div className="card-body"><h2 className="h5"><FiSettings /> Admission opportunities</h2><p className="text-muted small">Each opportunity belongs to one intake and can target one or more campuses.</p>{canManageVacancies && <form onSubmit={(e) => { e.preventDefault(); createVacancy.mutate(); }} className="row g-2">
        <div className="col-md-7"><input className="form-control" required placeholder="Opportunity title" value={vacancy.title} onChange={(e) => setVacancy({ ...vacancy, title: e.target.value })} /></div><div className="col-md-5"><input className="form-control" type="number" min="1" required placeholder="Available places" value={vacancy.openings_count} onChange={(e) => setVacancy({ ...vacancy, openings_count: Number(e.target.value) })} /></div>
        <div className="col-12"><input className="form-control" placeholder="Entry classes (e.g. P1, P2)" value={vacancy.grade_levels} onChange={(e) => setVacancy({ ...vacancy, grade_levels: e.target.value })} /></div>
        <div className="col-12"><select className="form-select" required value={vacancy.admission_intake} onChange={(e) => setVacancy({ ...vacancy, admission_intake: e.target.value })}><option value="">Admission period</option>{(intakes.data || []).map((i) => <option value={i.id} key={i.id}>{i.name}</option>)}</select></div>
        <div className="col-12"><textarea className="form-control" rows="2" placeholder="Public description and eligibility notes" value={vacancy.description} onChange={(e) => setVacancy({ ...vacancy, description: e.target.value })} /></div>
        <div className="col-12"><label className="form-label small">Campuses (optional; otherwise inherit the intake)</label><div className="d-flex flex-wrap gap-3">{campusOptions.map((c) => <label className="form-check" key={c.id}><input className="form-check-input" type="checkbox" checked={vacancy.campuses.includes(c.id)} onChange={() => toggleCampus(vacancy.campuses, (campuses) => setVacancy({ ...vacancy, campuses }), c.id)} /><span className="form-check-label">{c.name}</span></label>)}</div></div>
        <div className="col-12"><button className="btn btn-primary" disabled={createVacancy.isPending || !vacancy.admission_intake}><FiPlus /> Create opportunity</button></div>
      </form>}<hr />{(vacancies.data || []).map((item) => <div className="d-flex justify-content-between align-items-center border-bottom py-2" key={item.id}><span><strong>{item.title}</strong><small className="d-block text-muted">{item.grade_levels || 'Entry levels not specified'} · {item.is_published ? 'Published' : 'Not published'}</small></span><span className="badge text-bg-light">{item.remaining_openings ?? item.openings_count} places</span></div>)}</div></section></div>}
    </div>
    {canManageAdmissions && <section className="card border-0 shadow-sm mt-4"><div className="card-body"><h2 className="h5">Application form versions</h2><p className="text-muted small">Published forms are immutable. Changes should be published as a new version; existing applicant drafts keep their original form.</p>
      <div className="row g-2 align-items-end"><div className="col-md-5"><label className="form-label">Opportunity</label><select className="form-select" value={formVacancy} onChange={(e) => setFormVacancy(e.target.value)}><option value="">Choose an opportunity</option>{(vacancies.data || []).map((v) => <option key={v.id} value={v.id}>{v.title}</option>)}</select></div><div className="col-md-7"><label className="form-label">Add a school-specific question</label><div className="d-flex gap-2"><input className="form-control" placeholder="Question label" value={field.label} onChange={(e) => setField({ ...field, label: e.target.value })} /><select className="form-select" value={field.type} onChange={(e) => setField({ ...field, type: e.target.value })}><option value="text">Text</option><option value="textarea">Long answer</option><option value="number">Number</option><option value="date">Date</option><option value="select">Options</option><option value="checkbox">Checkbox</option></select><button type="button" className="btn btn-outline-primary" onClick={addField}><FiPlus /></button></div></div></div>
      <div className="row g-2 mt-2"><div className="col-sm-3"><label className="form-label small">Minimum age</label><input className="form-control" type="number" min="0" max="100" value={eligibility.minimum_age} onChange={(e) => setEligibility({ ...eligibility, minimum_age: e.target.value })} /></div><div className="col-sm-3"><label className="form-label small">Maximum age</label><input className="form-control" type="number" min="0" max="100" value={eligibility.maximum_age} onChange={(e) => setEligibility({ ...eligibility, maximum_age: e.target.value })} /></div><div className="col-sm-6 d-flex align-items-end pb-2"><div className="form-check"><input className="form-check-input" id="previous-school-required" type="checkbox" checked={eligibility.previous_school_required} onChange={(e) => setEligibility({ ...eligibility, previous_school_required: e.target.checked })} /><label className="form-check-label" htmlFor="previous-school-required">Require previous school information</label></div></div></div>
      {field.type === 'select' && <input className="form-control mt-2" placeholder="Comma-separated answer options" value={field.options} onChange={(e) => setField({ ...field, options: e.target.value })} />}
      <div className="form-check mt-2"><input className="form-check-input" id="question-required" type="checkbox" checked={field.required} onChange={(e) => setField({ ...field, required: e.target.checked })} /><label className="form-check-label" htmlFor="question-required">Question is required</label></div>
      <div className="row g-4 mt-2"><div className="col-md-6"><h3 className="h6">Questions</h3>{formFields.map((item) => <div key={item.key} className="d-flex justify-content-between border rounded p-2 mb-2"><span>{item.label}{item.required && ' *'} <small className="text-muted">({item.type})</small></span><button className="btn btn-sm btn-link text-danger" onClick={() => setFormFields(formFields.filter((x) => x.key !== item.key))}>Remove</button></div>)}</div><div className="col-md-6"><div className="d-flex justify-content-between"><h3 className="h6">Required documents</h3><button className="btn btn-sm btn-outline-primary" onClick={addDocument}><FiPlus /> Add</button></div>{documents.map((item) => <div key={item.key} className="d-flex justify-content-between border rounded p-2 mb-2"><span>{item.label}{item.required && ' *'}</span><button className="btn btn-sm btn-link text-danger" onClick={() => setDocuments(documents.filter((x) => x.key !== item.key))}>Remove</button></div>)}</div></div>
      <button className="btn btn-primary mt-3" disabled={!formVacancy || createForm.isPending || (formFields.length === 0 && documents.length === 0)} onClick={() => createForm.mutate()}>{createForm.isPending ? 'Publishing…' : 'Publish new form version'}</button>
    </div></section>}
  </div>;
}

function labelStatus(value = '') { return value.replace(/^\w/, (c) => c.toUpperCase()); }
