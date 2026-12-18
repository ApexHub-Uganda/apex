import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FiFileText, FiSearch, FiDownload, FiRefreshCw } from 'react-icons/fi';
import api from '../../services/api';
import { admissionApplicationsService, classesService } from '../../services/moduleService';
import { ApexLoader } from '../../components/ApexLoader';
import { EmptyState } from '../../components/EmptyState';
import PageHeader from '../../components/PageHeader';
import { usePermissions } from '../../hooks/usePermissions';
import './admissions-admin.css';

const statuses = ['pending', 'under_review', 'info_requested', 'approved', 'waitlisted', 'rejected', 'admitted', 'withdrawn'];
const label = (value = '') => value.replaceAll('_', ' ').replace(/^\w/, (c) => c.toUpperCase());

export default function AdmissionManagement() {
  const client = useQueryClient();
  const { isSchoolAdmin, canWriteFeature } = usePermissions();
  const canManage = isSchoolAdmin || canWriteFeature('admissions');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState(null);
  const [decision, setDecision] = useState('');
  const [message, setMessage] = useState('');
  const [internalNote, setInternalNote] = useState('');
  const [documentNote, setDocumentNote] = useState('');
  const [schoolClass, setSchoolClass] = useState('');
  const [notice, setNotice] = useState('');
  const query = useQuery({ queryKey: ['school-admission-applications', status], queryFn: () => admissionApplicationsService.list({ status: status || undefined, page_size: 100 }) });
  const classQuery = useQuery({ queryKey: ['admission-school-classes'], queryFn: () => classesService.list({ page_size: 100 }) });
  const rows = useMemo(() => (query.data || []).filter((item) => !search || `${item.full_name} ${item.parent_name} ${item.grade_applied} ${item.vacancy_title}`.toLowerCase().includes(search.toLowerCase())), [query.data, search]);
  const canReviewDocuments = canManage && selected && !['admitted', 'withdrawn', 'rejected'].includes(selected.status);
  const decide = useMutation({
    mutationFn: () => admissionApplicationsService.decide(selected.id, { decision, message, internal_note: internalNote }),
    onSuccess: (result) => { setNotice(result.message || 'Decision recorded.'); setSelected(result); setDecision(''); setMessage(''); setInternalNote(''); client.invalidateQueries({ queryKey: ['school-admission-applications'] }); },
    onError: (error) => setNotice(error.response?.data?.message || 'The decision could not be saved.'),
  });
  const admit = useMutation({
    mutationFn: () => admissionApplicationsService.admit(selected.id, schoolClass ? { school_class: schoolClass } : {}),
    onSuccess: (result) => { setSelected(result); setNotice(result.message || 'Learner enrolled.'); client.invalidateQueries({ queryKey: ['school-admission-applications'] }); },
    onError: (error) => setNotice(error.response?.data?.message || 'Learner enrollment could not be completed.'),
  });
  const reviewDocument = useMutation({
    mutationFn: async ({ document, nextStatus }) => {
      await api.patch(`/admissions/applications/${selected.id}/documents/${document.id}/review/`, {
        status: nextStatus,
        reviewer_note: documentNote,
      });
      if (nextStatus === 'rejected') {
        return admissionApplicationsService.decide(selected.id, {
          decision: 'info_requested',
          message: documentNote.trim() || `Please upload a replacement for ${document.original_name}.`,
        });
      }
      return admissionApplicationsService.get(selected.id);
    },
    onSuccess: (result) => { setSelected(result); setDocumentNote(''); setNotice('Document review saved.'); client.invalidateQueries({ queryKey: ['school-admission-applications'] }); },
    onError: (error) => setNotice(error.response?.data?.message || 'Document review could not be saved.'),
  });
  const download = async (doc) => {
    try {
      const response = await api.get(`/admissions/applications/${selected.id}/documents/${doc.id}/download/`, { responseType: 'blob' });
      const url = URL.createObjectURL(response.data);
      const anchor = window.document.createElement('a'); anchor.href = url; anchor.download = doc.original_name || 'application-document'; anchor.click(); URL.revokeObjectURL(url);
    } catch { setNotice('Document could not be downloaded. Check your access and try again.'); }
  };
  return <div className="container-fluid py-3 admission-admin-page">
    <PageHeader title="Admission applications" subtitle="Review applicant details, documents, and decisions." />
    {notice && <div className="alert alert-info" role="status">{notice}</div>}
    <div className="admission-admin-toolbar">
      <div className="input-group"><span className="input-group-text"><FiSearch /></span><input className="form-control" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search applicants, class, or opportunity" aria-label="Search applications" /></div>
      <select className="form-select" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status"><option value="">All statuses</option>{statuses.map((item) => <option key={item} value={item}>{label(item)}</option>)}</select>
      <button className="btn btn-outline-secondary" onClick={() => query.refetch()} aria-label="Refresh applications"><FiRefreshCw /></button>
    </div>
    {query.isLoading ? <ApexLoader label="Loading applications…" /> : query.isError ? <div className="alert alert-danger">Applications could not be loaded.</div> : rows.length === 0 ? <EmptyState icon={FiFileText} title="No applications found" description="Applications submitted to your school will appear here." /> : <div className="admission-admin-layout">
      <div className="table-responsive admission-table-wrap"><table className="table align-middle"><thead><tr><th>Learner</th><th>Entry</th><th>Campus</th><th>Submitted</th><th>Status</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id} className={selected?.id === row.id ? 'table-active' : ''} onClick={() => { setSelected(row); setDecision(''); }} role="button" tabIndex={0} onKeyDown={(e) => e.key === 'Enter' && setSelected(row)}>
        <td><strong>{row.full_name}</strong>{row.duplicate_flag && <span className="badge text-bg-warning ms-2">Possible duplicate</span>}<div className="small text-muted">Guardian: {row.parent_name} · {row.parent_email}</div></td><td>{row.grade_applied || row.vacancy_title || '—'}</td><td>{row.campus_name || '—'}</td><td>{row.submitted_at ? new Date(row.submitted_at).toLocaleDateString() : '—'}</td><td><span className="badge text-bg-light">{label(row.status)}</span></td>
      </tr>)}</tbody></table></div>
      {selected && <aside className="admission-review-panel"><div className="d-flex justify-content-between"><div><small className="text-muted">Application</small><h2>{selected.full_name}</h2></div><button className="btn-close" aria-label="Close details" onClick={() => setSelected(null)} /></div>
        <p className="text-muted">{selected.vacancy_title} · {label(selected.status)}</p>
        <dl className="row small"><dt className="col-5">Date of birth</dt><dd className="col-7">{selected.date_of_birth || '—'}</dd><dt className="col-5">Learner contact</dt><dd className="col-7">{selected.email || selected.phone || '—'}</dd><dt className="col-5">Previous school</dt><dd className="col-7">{selected.previous_school || '—'}</dd><dt className="col-5">Guardian contact</dt><dd className="col-7">{selected.parent_phone || '—'}</dd></dl>
        {selected.notes && <div className="alert alert-light small"><strong>Internal notes</strong><div className="mt-1">{selected.notes}</div></div>}
        <h3 className="h6 mt-3">Applicant documents</h3>{(selected.uploaded_documents || []).length ? <>{canReviewDocuments && <textarea className="form-control form-control-sm mb-2" rows={2} placeholder="Document feedback (sent to applicant when requesting a replacement)" value={documentNote} onChange={(e) => setDocumentNote(e.target.value)} />}{selected.uploaded_documents.map((doc) => <div className="border rounded p-2 mb-2" key={doc.id}><div className="d-flex justify-content-between align-items-center gap-2"><span className="text-break">{doc.original_name}<small className="d-block text-muted">{doc.category} · {doc.status}</small></span><button className="btn btn-sm btn-outline-primary flex-shrink-0" onClick={() => download(doc)}><FiDownload /> Download</button></div>{doc.reviewer_note && <small className="d-block text-muted mt-1">Review note: {doc.reviewer_note}</small>}{canReviewDocuments && <div className="d-flex gap-2 mt-2"><button className="btn btn-sm btn-outline-success" disabled={reviewDocument.isPending || doc.status === 'accepted'} onClick={() => reviewDocument.mutate({ document: doc, nextStatus: 'accepted' })}>Accept document</button><button className="btn btn-sm btn-outline-danger" disabled={reviewDocument.isPending || doc.status === 'rejected'} onClick={() => reviewDocument.mutate({ document: doc, nextStatus: 'rejected' })}>Request replacement</button></div>}</div>)}</> : <p className="small text-muted">No documents attached.</p>}
        <h3 className="h6 mt-3">Application history</h3>{(selected.events || []).map((event, index) => <div className="small border-start border-2 ps-2 mb-2" key={`${event.created_at}-${index}`}><strong>{label(event.action)}</strong> · {new Date(event.created_at).toLocaleString()}<div className="text-muted">{event.message || label(event.to_status)}</div></div>)}
        {canManage && selected.status !== 'admitted' && selected.status !== 'withdrawn' && <div className="border-top pt-3 mt-3"><h3 className="h6">Review decision</h3><select className="form-select mb-2" value={decision} onChange={(e) => setDecision(e.target.value)}><option value="">Choose decision</option>{['under_review', 'info_requested', 'approved', 'waitlisted', 'rejected'].map((item) => <option key={item} value={item}>{label(item)}</option>)}</select><textarea className="form-control mb-2" rows={2} placeholder="Message visible to applicant (required for information requests)" value={message} onChange={(e) => setMessage(e.target.value)} /><textarea className="form-control mb-2" rows={2} placeholder="Internal review note" value={internalNote} onChange={(e) => setInternalNote(e.target.value)} /><button className="btn btn-primary w-100" disabled={!decision || decide.isPending || (decision === 'info_requested' && !message.trim())} onClick={() => decide.mutate()}>{decide.isPending ? 'Saving…' : 'Save decision and notify applicant'}</button></div>}
        {canManage && selected.status === 'approved' && <div className="border-top pt-3 mt-3"><h3 className="h6">Complete learner enrollment</h3><p className="small text-muted">This creates a school learner record and links it to this application. The accepted place is reserved until enrollment.</p><select className="form-select mb-2" value={schoolClass} onChange={(e) => setSchoolClass(e.target.value)}><option value="">Use the opportunity’s entry class</option>{(classQuery.data || []).map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select><button className="btn btn-success w-100" disabled={admit.isPending} onClick={() => admit.mutate()}>{admit.isPending ? 'Creating learner record…' : 'Admit and create learner record'}</button></div>}
        {selected.status === 'admitted' && <p className="alert alert-success mt-3 mb-0">Learner record created and linked to this application.</p>}
      </aside>}
    </div>}
  </div>;
}
