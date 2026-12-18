/**
 * Supplemental entity configs for school-admin feature keys not in entityRegistry.jsx.
 * Merged by getEntityConfig — extras override base entries where keys collide.
 */
import {
  periodsService,
  classroomsService,
  gradingScalesService,

  reportCardsService,
  borrowsService,
  roomsService,
  allocationsService,
  stockMovementsService,
  procurementsService,
  performanceReviewsService,
  payslipsService,
  smsService,
  emailsService,
  broadcastsService,
  supportTicketsService,
  ticketRepliesService,
  eventsService,
  eventRegistrationsService,
  routesService,
  studentTransportService,
  invoicesService,
  feeCategoriesService,
  studentFeeBalancesService,
  feeDiscountsService,
  refundsService,
  miscIncomeService,
  financeNotesService,
  financialAccountsService,
  budgetsService,
  accountingPeriodsService,
  notificationsService,
  bookCategoriesService,
  bookSuppliersService,
  bookCopiesService,
  bookLocationsService,
  libraryAcquisitionsService,
  libraryAcquisitionLinesService,
  libraryPolicyService,
  libraryReservationsService,
  libraryFinesService,
  assignmentsService,
  attendanceService,
  classNoticesService,
  disciplineRemarksService,
  examinationSessionsService,
  leavesService,
  leaveTypesService,
  hrPositionsService,
  staffContractsService,
  staffDisciplineService,
  staffDocumentsService,
  staffQualificationsService,
  workSchedulesService,
  leaveBalancesService,
  employmentHistoryService,
  payrollRunsService,
} from '../services/moduleService';

const yesNo = (v) => (v ? 'Yes' : '—');

const redirectEntry = (redirectTo, subtitle, backLink = null) => ({
  subtitle,
  ...(backLink ? { backLink } : {}),
  columns: [],
  formFields: [],
  emptyForm: {},
  redirectTo,
});

const attendanceStatusOptions = [
  { value: 'present', label: 'Present' },
  { value: 'absent', label: 'Absent' },
  { value: 'late', label: 'Late' },
  { value: 'excused', label: 'Excused' },
];

const gradingScaleColumns = [
  { key: 'name', label: 'Scale', accessor: 'name', sortable: true },
  { key: 'grade', label: 'Grade', accessor: 'grade' },
  { key: 'min_score', label: 'Min Score', accessor: 'min_score' },
  { key: 'max_score', label: 'Max Score', accessor: 'max_score' },
  { key: 'grade_point', label: 'Points', accessor: 'grade_point' },
];

const gradingScaleFormFields = [
  { name: 'name', label: 'Scale Name', required: true, placeholder: 'e.g. A Grade' },
  { name: 'grade', label: 'Letter Grade', required: true, placeholder: 'A' },
  { name: 'min_score', label: 'Min Score', type: 'number', required: true },
  { name: 'max_score', label: 'Max Score', type: 'number', required: true },
  { name: 'grade_point', label: 'Grade Point', type: 'number' },
  { name: 'remarks', label: 'Remarks' },
];

const gradingScaleEmptyForm = {
  name: '', grade: '', min_score: '', max_score: '', grade_point: '', remarks: '',
};

export const ENTITY_REGISTRY_EXTRAS = {
  // ── Redirects to dedicated workspace pages ──────────────────────────────
  terms: redirectEntry(
    '/school-admin/academics/terms',
    'Manage academic terms within each school year',
    { to: '/school-admin/academics', label: 'Academics' },
  ),
  classes: redirectEntry(
    '/school-admin/classes',
    'Classes, streams, and enrolment capacity',
    { to: '/school-admin/academics', label: 'Academics' },
  ),
  streams: redirectEntry(
    '/school-admin/classes',
    'Streams are managed inside each class',
    { to: '/school-admin/academics', label: 'Academics' },
  ),
  student_management: redirectEntry(
    '/school-admin/students',
    'Student profiles, enrolment, and academic records',
  ),
  parent_management: redirectEntry(
    '/school-admin/parents',
    'Parents, guardians, and student linkage',
  ),
  staff_management: redirectEntry(
    '/school-admin/hr/staffs',
    'Staff directory, roles, and employment records',
    { to: '/school-admin/hr', label: 'HR' },
  ),
  student_billing: redirectEntry(
    '/school-admin/finance',
    'Student billing, invoices, and payment history',
    { to: '/school-admin/finance', label: 'Finance' },
  ),
  financial_reports: redirectEntry(
    '/school-admin/finance/reports',
    'Financial summaries and exportable reports',
    { to: '/school-admin/finance', label: 'Finance' },
  ),
  dashboard_analytics: redirectEntry(
    '/school-admin',
    'School overview, KPIs, and quick actions',
  ),
  reports: redirectEntry(
    '/school-admin/reports',
    'Generate and download school reports',
  ),
  statistics: redirectEntry(
    '/school-admin/analytics/statistics',
    'Enrollment, attendance, and performance statistics',
    { to: '/school-admin/analytics', label: 'Analytics' },
  ),
  data_snapshots: redirectEntry(
    '/school-admin/analytics/snapshots',
    'Point-in-time data snapshots for auditing',
    { to: '/school-admin/analytics', label: 'Analytics' },
  ),
  // user_accounts + multi_campus_support have dedicated pages.
  // school_settings / roles_permissions / delete_user are retired plan SKUs —
  // keep redirects only if a stale deep-link remains in an old session menu.

  hostel_management: redirectEntry(
    '/school-admin/hostel',
    'Hostel blocks, wardens, and capacity',
    { to: '/school-admin/hostel', label: 'Hostels' },
  ),

  parent_fee_statements: redirectEntry(
    '/school-admin/finance/statements',
    'Read-only fee statements for linked children',
    { to: '/school-admin/finance', label: 'Finance' },
  ),

  bursar_workspace: redirectEntry(
    '/school-admin/finance/bursar',
    'Bursar financial oversight and approvals',
    { to: '/school-admin/finance', label: 'Finance' },
  ),
  assistant_bursar_workspace: redirectEntry(
    '/school-admin/finance/assistant',
    'Assistant bursar daily collections workspace',
    { to: '/school-admin/finance', label: 'Finance' },
  ),
  transaction_approval: redirectEntry(
    '/school-admin/finance/approval',
    'Approve or reverse financial transactions',
    { to: '/school-admin/finance', label: 'Finance' },
  ),

  payment_recording: redirectEntry(
    '/school-admin/finance/payments',
    'Record student fee payments',
    { to: '/school-admin/finance', label: 'Finance' },
  ),

  finance_analytics: redirectEntry(
    '/school-admin/finance/analytics',
    'Finance dashboards and collection KPIs',
    { to: '/school-admin/finance', label: 'Finance' },
  ),

  student_documents: redirectEntry(
    '/school-admin/admissions',
    'Student documents and admission files',
    { to: '/school-admin/admissions', label: 'Admissions' },
  ),
  reservations: {
    service: libraryReservationsService,
    queryKey: ['library-reservations'],
    createLabel: 'Reserve Book',
    subtitle: 'Manage school-scoped holds and reservation fulfilment',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'book', label: 'Book', accessor: 'book' },
      { key: 'borrower_name', label: 'Borrower', accessor: 'borrower_name' },
      { key: 'reserved_date', label: 'Reserved', accessor: 'reserved_date' },
      { key: 'expires_date', label: 'Expires', accessor: 'expires_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'book', label: 'Book', type: 'select', required: true, optionsFrom: 'books' },
      { name: 'borrower_type', label: 'Borrower Type', type: 'select', required: true, options: [
        { value: 'student', label: 'Student' }, { value: 'staff', label: 'Staff' },
      ] },
      { name: 'student', label: 'Student', type: 'select', optionsFrom: 'students' },
      { name: 'staff', label: 'Staff', type: 'select', optionsFrom: 'staff' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { book: '', borrower_type: 'student', student: '', staff: '', notes: '' },
    rowActions: [
      { key: 'fulfill', label: 'Fulfill', action: 'fulfill', variant: 'primary', show: (row) => row.status === 'pending' },
      { key: 'cancel', label: 'Cancel', action: 'cancel', show: (row) => row.status === 'pending' },
    ],
  },
  librarian_workspace: redirectEntry(
    '/school-admin/library',
    'Library operational workspace and circulation summary',
    { to: '/school-admin/library', label: 'Library' },
  ),
  library_reports: redirectEntry(
    '/school-admin/reports',
    'Library reports are available from the school reporting workspace.',
    { to: '/school-admin/library', label: 'Library' },
  ),
  library_copy_inventory: {
    service: bookCopiesService,
    queryKey: ['library-book-copies'],
    createLabel: 'Add Copy',
    subtitle: 'Track every copy by its unique accession number and shelf location',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'accession_number', label: 'Accession', accessor: 'accession_number', sortable: true },
      { key: 'book_title', label: 'Title', accessor: 'book_title' },
      { key: 'condition', label: 'Condition', accessor: 'condition' },
      { key: 'status', label: 'Status', accessor: 'status' },
      { key: 'shelf_location', label: 'Shelf', accessor: 'shelf_location' },
    ],
    formFields: [
      { name: 'book', label: 'Book', type: 'select', required: true, optionsFrom: 'books' },
      { name: 'accession_number', label: 'Accession Number', required: true },
      { name: 'location', label: 'Location', type: 'select', optionsFrom: 'book_locations' },
      { name: 'shelf_location', label: 'Shelf Location' },
      { name: 'condition', label: 'Condition', type: 'select', options: [
        { value: 'new', label: 'New' }, { value: 'good', label: 'Good' }, { value: 'fair', label: 'Fair' }, { value: 'poor', label: 'Poor' }, { value: 'damaged', label: 'Damaged' },
      ] },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { book: '', accession_number: '', location: '', shelf_location: '', condition: 'good', notes: '' },
    allowEdit: false,
    rowActions: [
      { key: 'mark-available', label: 'Mark Available', action: 'adjustStatus', payload: () => ({ status: 'available', condition: 'good', reason: 'Inventory status corrected by library staff.' }), show: (row) => row.status !== 'available' && row.status !== 'borrowed' },
      { key: 'mark-damaged', label: 'Mark Damaged', action: 'adjustStatus', prompt: { title: 'Reason for marking copy damaged', input: 'text', field: 'reason', inputLabel: 'Reason', inputRequired: true }, payload: () => ({ status: 'damaged', condition: 'damaged' }), show: (row) => row.status === 'available' },
    ],
  },
  library_locations: {
    service: bookLocationsService,
    queryKey: ['library-locations'],
    createLabel: 'Add Location',
    subtitle: 'Organize physical collections by room, shelf block, or section',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'name', label: 'Location', accessor: 'name', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'section', label: 'Section', accessor: 'section' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'name', label: 'Location Name', required: true }, { name: 'code', label: 'Code' },
      { name: 'section', label: 'Section' }, { name: 'description', label: 'Description', type: 'textarea' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    emptyForm: { name: '', code: '', section: '', description: '', is_active: true },
  },
  library_acquisitions: {
    service: libraryAcquisitionsService,
    queryKey: ['library-acquisitions'],
    createLabel: 'Record Acquisition',
    subtitle: 'Record purchases, donations, transfers, and other receipt references',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'reference', label: 'Reference', accessor: 'reference' }, { key: 'source', label: 'Source', accessor: 'source' },
      { key: 'received_date', label: 'Received', accessor: 'received_date' }, { key: 'total_cost', label: 'Total Cost', accessor: 'total_cost' },
    ],
    formFields: [
      { name: 'source', label: 'Source', type: 'select', options: [
        { value: 'purchase', label: 'Purchase' }, { value: 'donation', label: 'Donation' }, { value: 'transfer', label: 'Transfer' }, { value: 'other', label: 'Other' },
      ] },
      { name: 'supplier', label: 'Supplier', type: 'select', optionsFrom: 'book_suppliers' },
      { name: 'reference', label: 'Reference' }, { name: 'received_date', label: 'Received Date', type: 'date', required: true },
      { name: 'total_cost', label: 'Total Cost', type: 'number' }, { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { source: 'purchase', supplier: '', reference: '', received_date: '', total_cost: 0, notes: '' },
  },
  library_acquisition_lines: {
    service: libraryAcquisitionLinesService,
    queryKey: ['library-acquisition-lines'],
    createLabel: 'Receive Copies',
    subtitle: 'Receiving an acquisition line creates accessioned copies and updates catalogue availability atomically',
    backLink: { to: '/school-admin/library/acquisitions', label: 'Acquisitions' },
    columns: [
      { key: 'acquisition', label: 'Acquisition', accessor: 'acquisition' },
      { key: 'book', label: 'Book', accessor: 'book' }, { key: 'quantity', label: 'Quantity', accessor: 'quantity' },
      { key: 'condition', label: 'Condition', accessor: 'condition' }, { key: 'unit_cost', label: 'Unit Cost', accessor: 'unit_cost' },
    ],
    formFields: [
      { name: 'acquisition', label: 'Acquisition Record', type: 'select', required: true, optionsFrom: 'acquisitions' },
      { name: 'book', label: 'Book', type: 'select', required: true, optionsFrom: 'books' },
      { name: 'quantity', label: 'Copies Received', type: 'number', required: true },
      { name: 'condition', label: 'Condition', type: 'select', options: [
        { value: 'new', label: 'New' }, { value: 'good', label: 'Good' }, { value: 'fair', label: 'Fair' }, { value: 'poor', label: 'Poor' },
      ] },
      { name: 'location', label: 'Location', type: 'select', optionsFrom: 'book_locations' },
      { name: 'unit_cost', label: 'Unit Cost', type: 'number' },
    ],
    emptyForm: { acquisition: '', book: '', quantity: 1, condition: 'good', location: '', unit_cost: 0 },
    allowEdit: false,
    deletable: false,
  },
  library_policy: {
    service: {
      list: async () => [await libraryPolicyService.get()],
      update: (_id, payload) => libraryPolicyService.update(payload),
    },
    queryKey: ['library-policy'],
    createLabel: 'Save Policy',
    creatable: false,
    deletable: false,
    subtitle: 'Set loan limits, durations, late fees, renewals, and reservation availability',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'max_books_per_student', label: 'Student Loan Limit', accessor: 'max_books_per_student' },
      { key: 'max_books_per_staff', label: 'Staff Loan Limit', accessor: 'max_books_per_staff' },
      { key: 'loan_days', label: 'Loan Days', accessor: 'loan_days' },
      { key: 'overdue_fine_per_day', label: 'Fine Per Day', accessor: 'overdue_fine_per_day' },
    ],
    formFields: [
      { name: 'max_books_per_student', label: 'Maximum Active Loans Per Student', type: 'number', required: true },
      { name: 'max_books_per_staff', label: 'Maximum Active Loans Per Staff', type: 'number', required: true },
      { name: 'loan_days', label: 'Loan Duration (Days)', type: 'number', required: true },
      { name: 'renewal_days', label: 'Renewal Extension (Days)', type: 'number', required: true },
      { name: 'max_renewals', label: 'Maximum Renewals', type: 'number', required: true },
      { name: 'overdue_fine_per_day', label: 'Overdue Fine Per Day', type: 'number', required: true },
      { name: 'reservation_days', label: 'Reservation Hold (Days)', type: 'number', required: true },
      { name: 'reservations_enabled', label: 'Allow Reservations', type: 'checkbox' },
    ],
    emptyForm: {},
  },
  // ── Academics ─────────────────────────────────────────────────────────
  periods: {
    service: periodsService,
    queryKey: ['periods'],
    createLabel: 'Add Period',
    subtitle: 'School-wide bell schedule (same from–to times every day). Prefer Timetable builder for bulk edit.',
    backLink: { to: '/school-admin/academics/timetable/wizard', label: 'Timetable builder' },
    columns: [
      { key: 'name', label: 'Period', accessor: 'name', sortable: true },
      { key: 'start_time', label: 'From', accessor: 'start_time' },
      { key: 'end_time', label: 'To', accessor: 'end_time' },
      { key: 'sort_order', label: 'Order', accessor: 'sort_order' },
      { key: 'is_break', label: 'Break', render: (row) => yesNo(row.is_break) },
    ],
    formFields: [
      { name: 'name', label: 'Name', required: true, placeholder: 'e.g. Period 1, or Lunch / Tea break if break' },
      { name: 'start_time', label: 'From', type: 'time', required: true },
      { name: 'end_time', label: 'To', type: 'time', required: true },
      { name: 'sort_order', label: 'Sort Order', type: 'number' },
      { name: 'is_break', label: 'Break Period', type: 'checkbox', checkboxLabel: 'This is a break (use Name for Lunch, Tea, Assembly…)' },
    ],
    emptyForm: { name: '', start_time: '', end_time: '', sort_order: 1, is_break: false },
  },

  classrooms: {
    service: classroomsService,
    queryKey: ['classrooms'],
    createLabel: 'Add Classroom',
    subtitle: 'Physical rooms used for teaching and labs',
    backLink: { to: '/school-admin/academics', label: 'Academics' },
    columns: [
      { key: 'name', label: 'Room', accessor: 'name', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'building', label: 'Building', accessor: 'building' },
      { key: 'capacity', label: 'Capacity', accessor: 'capacity' },
      { key: 'is_available', label: 'Available', render: (row) => yesNo(row.is_available) },
    ],
    formFields: [
      { name: 'name', label: 'Room Name', required: true },
      { name: 'code', label: 'Room Code', required: true },
      { name: 'building', label: 'Building' },
      { name: 'floor', label: 'Floor' },
      { name: 'capacity', label: 'Capacity', type: 'number' },
      { name: 'room_type', label: 'Type', type: 'select', options: [
        { value: 'classroom', label: 'Classroom' },
        { value: 'lab', label: 'Laboratory' },
        { value: 'hall', label: 'Hall' },
        { value: 'office', label: 'Office' },
        { value: 'other', label: 'Other' },
      ] },
      { name: 'is_available', label: 'Available', type: 'checkbox', checkboxLabel: 'Room is available for use' },
    ],
    emptyForm: {
      name: '', code: '', building: '', floor: '', capacity: 40,
      room_type: 'classroom', is_available: true,
    },
  },

  grading: {
    redirectTo: '/school-admin/academics/grading',
    subtitle: 'Named grading schemes with score ranges and letter grades',
    backLink: { to: '/school-admin/academics', label: 'Academics' },
  },

  assignments: {
    redirectTo: '/school-admin/academics/assignments',
    subtitle: 'Enter marks and calculate grades for your teaching assignments',
    backLink: { to: '/school-admin/academics', label: 'Academics' },
  },

  // ── Examinations ────────────────────────────────────────────────────────
  grade_calculation: {
    redirectTo: '/school-admin/examinations/grades',
    subtitle: 'Apply a grading scheme to entered marks and generate letter grades',
    backLink: { to: '/school-admin/examinations', label: 'Examinations' },
  },

  marks_entry: redirectEntry(
    '/school-admin/examinations/marks',
    'Subject-first marks entry workflow',
    { to: '/school-admin/examinations', label: 'Examinations' },
  ),

  marks_approval: redirectEntry(
    '/school-admin/examinations/approval',
    'Review and approve submitted mark sheets',
    { to: '/school-admin/examinations', label: 'Examinations' },
  ),

  assessment_management: redirectEntry(
    '/school-admin/examinations/assessments',
    'Promote learners, issue completion certificates, and publish draft exams',
    { to: '/school-admin/examinations', label: 'Examinations' },
  ),

  teacher_workspace: redirectEntry(
    '/school-admin/academics/teacher',
    'Personal teaching dashboard',
    { to: '/school-admin/academics', label: 'Academics' },
  ),

  hod_workspace: redirectEntry(
    '/school-admin/academics/hod',
    'Department academic coordination',
    { to: '/school-admin/academics', label: 'Academics' },
  ),

  dos_workspace: redirectEntry(
    '/school-admin/academics/dos',
    'School-wide academic oversight',
    { to: '/school-admin/academics', label: 'Academics' },
  ),

  class_teacher_tools: redirectEntry(
    '/school-admin/academics/class-teacher',
    'Class welfare tools for assigned class teachers',
    { to: '/school-admin/academics/teacher', label: 'Teacher Workspace' },
  ),

  lesson_attendance: redirectEntry(
    '/school-admin/attendance/lessons',
    'Mark attendance per lesson session',
    { to: '/school-admin/attendance', label: 'Attendance' },
  ),

  examination_sessions: {
    service: examinationSessionsService,
    queryKey: ['examination-sessions'],
    singleton: { type: 'examination_session', title: 'Current exam period' },
    createLabel: 'Add Exam Session',
    subtitle: 'School-wide examination windows — open one period, edit or end it anytime. Mark sheets are created for assigned teachers automatically.',
    backLink: { to: '/school-admin/examinations', label: 'Examinations' },
    columns: [
      { key: 'name', label: 'Session', accessor: 'name', sortable: true },
      { key: 'academic_year_name', label: 'Year', accessor: 'academic_year_name' },
      { key: 'term_name', label: 'Term', accessor: 'term_name' },
      { key: 'start_date', label: 'Starts', accessor: 'start_date' },
      { key: 'end_date', label: 'Ends', accessor: 'end_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'name', label: 'Session Name', required: true },
      { name: 'academic_year', label: 'Academic Year', type: 'select', required: true, optionsFrom: 'academic_years' },
      { name: 'term', label: 'Term', type: 'select', optionsFrom: 'terms' },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'end_date', label: 'End Date', type: 'date', required: true },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'planned', label: 'Planned' },
        { value: 'active', label: 'Active (open for marks)' },
        { value: 'closed', label: 'Closed' },
      ] },
      { name: 'description', label: 'Description', type: 'textarea' },
    ],
    emptyForm: {
      name: '', academic_year: '', term: '', start_date: '', end_date: '',
      status: 'active', description: '',
    },
    rowActions: [
      {
        key: 'activate',
        label: 'Activate',
        action: 'update',
        variant: 'primary',
        show: (row) => !row.is_previous && (row.status === 'planned' || row.status === 'closed'),
        payload: () => ({ status: 'active' }),
        confirm: {
          title: 'Activate exam period?',
          text: 'Teachers will be able to enter marks. Mark sheets are provisioned for assigned subjects.',
          confirmText: 'Yes, activate',
        },
      },
      {
        key: 'close',
        label: 'Close',
        action: 'update',
        show: (row) => !row.is_previous && (row.status === 'active' || row.status === 'planned'),
        payload: () => ({ status: 'closed', end_date: new Date().toISOString().slice(0, 10) }),
        confirm: {
          title: 'Close exam period?',
          text: 'A new exam period can be created after this is closed. Entered marks are kept.',
          confirmText: 'Yes, close',
        },
      },
    ],
  },

  class_notices: {
    service: classNoticesService,
    queryKey: ['class-notices'],
    createLabel: 'Add Notice',
    subtitle: 'Notices for your assigned class',
    backLink: { to: '/school-admin/academics/class-teacher', label: 'Class Teacher' },
    columns: [
      { key: 'title', label: 'Title', accessor: 'title', sortable: true },
      { key: 'school_class_name', label: 'Class', accessor: 'school_class_name' },
      {
        key: 'is_published',
        label: 'Published',
        render: (row) => (row.is_published
          ? <span className="badge text-bg-success-subtle border text-success">Published</span>
          : 'Draft'),
      },
    ],
    formFields: [
      { name: 'school_class', label: 'Class', type: 'select', required: true, optionsFrom: 'classes' },
      { name: 'title', label: 'Title', required: true },
      { name: 'body', label: 'Body', type: 'textarea', required: true },
      { name: 'is_published', label: 'Published', type: 'checkbox', checkboxLabel: 'Publish immediately' },
    ],
    emptyForm: { school_class: '', title: '', body: '', is_published: false },
  },

  discipline_remarks: {
    service: disciplineRemarksService,
    queryKey: ['discipline-remarks'],
    createLabel: 'Add Remark',
    subtitle: 'Student discipline and welfare remarks',
    backLink: { to: '/school-admin/academics', label: 'Academics' },
    columns: [
      { key: 'student_name', label: 'Student', accessor: 'student_name' },
      { key: 'school_class_name', label: 'Class', accessor: 'school_class_name' },
      { key: 'remark_type', label: 'Type', accessor: 'remark_type' },
      { key: 'title', label: 'Title', accessor: 'title' },
      { key: 'incident_date', label: 'Date', accessor: 'incident_date' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'school_class', label: 'Class', type: 'select', required: true, optionsFrom: 'classes' },
      { name: 'remark_type', label: 'Type', type: 'select', required: true, options: [
        { value: 'commendation', label: 'Commendation' },
        { value: 'warning', label: 'Warning' },
        { value: 'sanction', label: 'Sanction' },
      ] },
      { name: 'title', label: 'Title', required: true },
      { name: 'description', label: 'Description', type: 'textarea', required: true },
      { name: 'incident_date', label: 'Incident Date', type: 'date', required: true },
      { name: 'subject', label: 'Subject', type: 'select', optionsFrom: 'subjects' },
      { name: 'term', label: 'Term', type: 'select', optionsFrom: 'terms' },
    ],
    emptyForm: {
      student: '', school_class: '', remark_type: 'warning', status: 'open', title: '',
      description: '', incident_date: '', subject: '', term: '',
      suspension_days: '', parent_meeting_on: '', counsellor_referral: false, conduct_points: 0,
    },
  },

  report_cards: {
    service: reportCardsService,
    queryKey: ['report-cards'],
    createLabel: 'Generate Report Card',
    subtitle: 'Prefer Academics → Report Cards for class-level generation & broadsheets',
    backLink: { to: '/school-admin/academics/report-cards', label: 'Report card pipeline' },
    columns: [
      { key: 'student', label: 'Student', accessor: 'student' },
      { key: 'term', label: 'Term', accessor: 'term' },
      { key: 'school_class', label: 'Class', accessor: 'school_class' },
      { key: 'average_score', label: 'Average', accessor: 'average_score' },
      { key: 'rank', label: 'Rank', accessor: 'rank' },
      {
        key: 'is_published',
        label: 'Status',
        render: (row) => (row.is_published
          ? <span className="badge text-bg-success-subtle border text-success">Report card</span>
          : <span className="badge text-bg-warning-subtle border text-warning">Results only</span>),
      },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'term', label: 'Term', type: 'select', required: true, optionsFrom: 'terms' },
      { name: 'school_class', label: 'Class', type: 'select', required: true, optionsFrom: 'classes' },
      { name: 'remarks', label: 'Remarks', type: 'textarea' },
      { name: 'teacher_remarks', label: 'Teacher Remarks', type: 'textarea' },
      { name: 'is_published', label: 'Published', type: 'checkbox', checkboxLabel: 'Publish as report card (parents / portal)' },
    ],
    emptyForm: {
      student: '', term: '', school_class: '', remarks: '',
      teacher_remarks: '', is_published: false,
    },
  },

  // ── Attendance ──────────────────────────────────────────────────────────
  attendance_sessions: redirectEntry(
    '/school-admin/attendance/sessions',
    'Recent class and lesson attendance rolls with present/absent summary and print',
    { to: '/school-admin/attendance', label: 'Attendance' },
  ),

  staff_attendance: redirectEntry(
    '/school-admin/attendance/staff',
    'GPS staff sign-in / sign-out within the school campus boundary',
    { to: '/school-admin/attendance', label: 'Attendance' },
  ),

  // ── Finance & payroll ───────────────────────────────────────────────────
  fee_categories: {
    service: feeCategoriesService,
    queryKey: ['fee-categories'],
    createLabel: 'Add Category',
    subtitle: 'Fee categories used in billing structures',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'name', label: 'Name', accessor: 'name', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'name', label: 'Category Name', required: true },
      { name: 'code', label: 'Code' },
      { name: 'description', label: 'Description', type: 'textarea' },
      { name: 'is_active', label: 'Active', type: 'checkbox', checkboxLabel: 'Category is active' },
    ],
    emptyForm: { name: '', code: '', description: '', is_active: true },
  },

  debtor_management: {
    service: studentFeeBalancesService,
    queryKey: ['student-fee-balances'],
    subtitle: 'Outstanding student fee balances by term',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    searchKeys: ['student_name', 'admission_number', 'class_name', 'term_name', 'balance', 'status'],
    columns: [
      { key: 'student_name', label: 'Student', accessor: 'student_name', sortable: true },
      { key: 'admission_number', label: 'Admission', accessor: 'admission_number' },
      { key: 'class_name', label: 'Class', accessor: 'class_name' },
      { key: 'term_name', label: 'Term', accessor: 'term_name' },
      { key: 'balance', label: 'Balance (UGX)', accessor: 'balance' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [],
    emptyForm: {},
    creatable: false,
    allowEdit: false,
    deletable: false,
    readOnly: true,
  },

  discounts: {
    service: feeDiscountsService,
    queryKey: ['fee-discounts'],
    createLabel: 'Add Discount',
    subtitle: 'Fee discounts, waivers, and scholarships',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    searchKeys: ['student_name', 'discount_type', 'amount', 'status', 'reason'],
    columns: [
      { key: 'student_name', label: 'Student', accessor: 'student_name' },
      { key: 'discount_type', label: 'Type', accessor: 'discount_type' },
      { key: 'amount', label: 'Amount (UGX)', accessor: 'amount' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'discount_type', label: 'Type', type: 'select', required: true, options: [
        { value: 'waiver', label: 'Waiver' },
        { value: 'scholarship', label: 'Scholarship' },
        { value: 'sibling', label: 'Sibling' },
        { value: 'other', label: 'Other' },
      ] },
      { name: 'amount', label: 'Amount (UGX)', type: 'number' },
      { name: 'percent', label: 'Percent', type: 'number' },
      { name: 'reason', label: 'Reason', type: 'textarea', required: true },
    ],
    emptyForm: { student: '', discount_type: 'waiver', amount: '', percent: '', reason: '' },
  },

  refunds: {
    service: refundsService,
    queryKey: ['refunds'],
    createLabel: 'Request Refund',
    subtitle: 'Process and track fee refunds',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    searchKeys: ['student_name', 'amount', 'status', 'reason'],
    columns: [
      { key: 'student_name', label: 'Student', accessor: 'student_name' },
      { key: 'amount', label: 'Amount (UGX)', accessor: 'amount' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'fee_payment', label: 'Payment', type: 'select', required: true, optionsFrom: 'feePayments' },
      { name: 'amount', label: 'Amount (UGX)', type: 'number', required: true },
      { name: 'reason', label: 'Reason', type: 'textarea', required: true },
    ],
    emptyForm: { fee_payment: '', amount: '', reason: '' },
  },

  misc_income: {
    service: miscIncomeService,
    queryKey: ['misc-income'],
    createLabel: 'Record Income',
    subtitle: 'Non-fee school income',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'description', label: 'Description', accessor: 'description', sortable: true },
      { key: 'amount', label: 'Amount (UGX)', accessor: 'amount' },
      { key: 'income_date', label: 'Date', accessor: 'income_date' },
      { key: 'account_name', label: 'Account', accessor: 'account_name' },
    ],
    formFields: [
      { name: 'description', label: 'Description', required: true },
      { name: 'amount', label: 'Amount (UGX)', type: 'number', required: true },
      { name: 'income_date', label: 'Date', type: 'date', required: true },
      { name: 'account', label: 'Account', type: 'select', optionsFrom: 'financialAccounts' },
      { name: 'reference', label: 'Reference' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: {
      description: '', amount: '',
      income_date: new Date().toISOString().slice(0, 10),
      account: '', reference: '', notes: '',
    },
  },

  finance_notes: {
    service: financeNotesService,
    queryKey: ['finance-notes'],
    createLabel: 'Add Note',
    subtitle: 'Notes on student accounts and transactions',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'author_name', label: 'Author', accessor: 'author_name' },
      { key: 'content', label: 'Note', accessor: 'content' },
      { key: 'created_at', label: 'Created', accessor: 'created_at' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', optionsFrom: 'students' },
      { name: 'content', label: 'Note', type: 'textarea', required: true },
    ],
    emptyForm: { student: '', content: '' },
  },

  budget_management: {
    service: budgetsService,
    queryKey: ['budgets'],
    createLabel: 'Add Budget',
    subtitle: 'School budget planning and tracking',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'name', label: 'Budget', accessor: 'name', sortable: true },
      { key: 'academic_year_name', label: 'Year', accessor: 'academic_year_name' },
      { key: 'allocated_amount', label: 'Allocated (UGX)', accessor: 'allocated_amount' },
      { key: 'spent_amount', label: 'Spent (UGX)', accessor: 'spent_amount' },
    ],
    formFields: [
      { name: 'name', label: 'Budget Name', required: true },
      { name: 'academic_year', label: 'Academic Year', type: 'select', required: true, optionsFrom: 'academic_years' },
      { name: 'term', label: 'Term', type: 'select', optionsFrom: 'terms' },
      { name: 'allocated_amount', label: 'Allocated (UGX)', type: 'number', required: true },
      { name: 'account', label: 'Account', type: 'select', optionsFrom: 'financialAccounts' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { name: '', academic_year: '', term: '', allocated_amount: '', account: '', notes: '' },
  },

  financial_accounts: {
    service: financialAccountsService,
    queryKey: ['financial-accounts'],
    createLabel: 'Add Account',
    subtitle: 'Chart of accounts and balances',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'name', label: 'Account', accessor: 'name', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'account_type', label: 'Type', accessor: 'account_type' },
      { key: 'balance', label: 'Balance (UGX)', accessor: 'balance' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'name', label: 'Account Name', required: true },
      { name: 'code', label: 'Code' },
      { name: 'account_type', label: 'Type', type: 'select', required: true, options: [
        { value: 'asset', label: 'Asset' },
        { value: 'liability', label: 'Liability' },
        { value: 'income', label: 'Income' },
        { value: 'expense', label: 'Expense' },
      ] },
      { name: 'balance', label: 'Opening Balance (UGX)', type: 'number' },
      { name: 'is_active', label: 'Active', type: 'checkbox', checkboxLabel: 'Account is active' },
    ],
    emptyForm: { name: '', code: '', account_type: 'income', balance: 0, is_active: true },
  },

  accounting_periods: {
    service: accountingPeriodsService,
    queryKey: ['accounting-periods'],
    createLabel: 'Add Period',
    subtitle: 'Open and close financial reporting periods',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    columns: [
      { key: 'name', label: 'Period', accessor: 'name', sortable: true },
      { key: 'start_date', label: 'Start', accessor: 'start_date' },
      { key: 'end_date', label: 'End', accessor: 'end_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'name', label: 'Period Name', required: true },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'end_date', label: 'End Date', type: 'date', required: true },
    ],
    emptyForm: { name: '', start_date: '', end_date: '' },
  },

  invoice_generation: {
    service: invoicesService,
    queryKey: ['invoices'],
    createLabel: 'Create Invoice',
    subtitle: 'Generate student fee invoices',
    backLink: { to: '/school-admin/finance', label: 'Finance' },
    searchKeys: ['invoice_number', 'student_name', 'student', 'status', 'total_amount'],
    columns: [
      { key: 'invoice_number', label: 'Invoice #', accessor: 'invoice_number', sortable: true },
      { key: 'student', label: 'Student', accessor: 'student' },
      { key: 'issue_date', label: 'Issued', accessor: 'issue_date' },
      { key: 'total_amount', label: 'Total (UGX)', accessor: 'total_amount' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'invoice_number', label: 'Invoice Number', required: true },
      { name: 'issue_date', label: 'Issue Date', type: 'date', required: true },
      { name: 'due_date', label: 'Due Date', type: 'date', required: true },
      { name: 'total_amount', label: 'Total Amount (UGX)', type: 'number', required: true },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: {
      student: '', invoice_number: '', issue_date: new Date().toISOString().slice(0, 10),
      due_date: '', total_amount: '', notes: '',
    },
  },

  payroll_runs: {
    service: payrollRunsService,
    queryKey: ['payroll-runs'],
    createLabel: 'New Payroll Run',
    subtitle: 'Monthly payroll processing by pay period',
    backLink: { to: '/school-admin/payroll', label: 'Payroll' },
    columns: [
      { key: 'title', label: 'Title', accessor: 'title', sortable: true },
      { key: 'period_start', label: 'Period Start', accessor: 'period_start' },
      { key: 'period_end', label: 'Period End', accessor: 'period_end' },
      { key: 'status', label: 'Status', accessor: 'status' },
      { key: 'total_amount', label: 'Total (UGX)', accessor: 'total_amount' },
    ],
    formFields: [
      { name: 'title', label: 'Run Title', required: true, placeholder: 'July 2026 Payroll' },
      { name: 'period_start', label: 'Period Start', type: 'date', required: true },
      { name: 'period_end', label: 'Period End', type: 'date', required: true },
    ],
    emptyForm: { title: '', period_start: '', period_end: '' },
  },

  payslips: {
    service: payslipsService,
    queryKey: ['payslips'],
    createLabel: 'Add Payslip',
    subtitle: 'Staff payslips linked to payroll runs',
    backLink: { to: '/school-admin/payroll', label: 'Payroll' },
    columns: [
      { key: 'staff', label: 'Staff', accessor: 'staff' },
      { key: 'payroll_run', label: 'Payroll Run', accessor: 'payroll_run' },
      { key: 'net_salary', label: 'Net (UGX)', accessor: 'net_salary' },
      { key: 'is_paid', label: 'Paid', render: (row) => yesNo(row.is_paid) },
    ],
    formFields: [
      { name: 'payroll_run', label: 'Payroll Run', type: 'select', required: true, optionsFrom: 'payrollRuns' },
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'basic_salary', label: 'Basic Salary (UGX)', type: 'number', required: true },
      { name: 'net_salary', label: 'Net Salary (UGX)', type: 'number', required: true },
    ],
    emptyForm: { payroll_run: '', staff: '', basic_salary: '', net_salary: '' },
  },

  // ── Library ─────────────────────────────────────────────────────────────
  book_categories: {
    service: bookCategoriesService,
    queryKey: ['library-book-categories'],
    createLabel: 'Add Category',
    subtitle: 'Organise catalogue titles into school library categories',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'name', label: 'Category', accessor: 'name', sortable: true },
      { key: 'description', label: 'Description', accessor: 'description' },
    ],
    formFields: [
      { name: 'name', label: 'Category Name', required: true },
      { name: 'description', label: 'Description', type: 'textarea' },
    ],
    emptyForm: { name: '', description: '' },
  },

  book_suppliers: {
    service: bookSuppliersService,
    queryKey: ['library-suppliers'],
    createLabel: 'Add Supplier',
    subtitle: 'Library vendors and donation sources',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'name', label: 'Supplier', accessor: 'name', sortable: true },
      { key: 'contact_person', label: 'Contact', accessor: 'contact_person' },
      { key: 'phone', label: 'Phone', accessor: 'phone' },
      { key: 'email', label: 'Email', accessor: 'email' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'name', label: 'Supplier Name', required: true },
      { name: 'contact_person', label: 'Contact Person' },
      { name: 'phone', label: 'Phone' },
      { name: 'email', label: 'Email', type: 'email' },
      { name: 'address', label: 'Address', type: 'textarea' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    emptyForm: { name: '', contact_person: '', phone: '', email: '', address: '', notes: '', is_active: true },
  },

  borrowing: {
    service: borrowsService,
    queryKey: ['library-borrows'],
    createLabel: 'Issue Book',
    subtitle: 'Issue books to students and track due dates',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'book', label: 'Book', accessor: 'book' },
      { key: 'borrower_name', label: 'Borrower', accessor: 'borrower_name' },
      { key: 'copy_accession', label: 'Copy', accessor: 'copy_accession' },
      { key: 'borrowed_date', label: 'Borrowed', accessor: 'borrowed_date' },
      { key: 'due_date', label: 'Due', accessor: 'due_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'book', label: 'Book', type: 'select', required: true, optionsFrom: 'books' },
      { name: 'borrower_type', label: 'Borrower Type', type: 'select', required: true, options: [
        { value: 'student', label: 'Student' }, { value: 'staff', label: 'Staff' },
      ] },
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'staff', label: 'Staff member', type: 'select', optionsFrom: 'staff' },
      { name: 'borrowed_date', label: 'Borrowed Date', type: 'date', required: true },
      { name: 'due_date', label: 'Due Date', type: 'date', required: true },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: {
      book: '', borrower_type: 'student', student: '', staff: '',
      borrowed_date: new Date().toISOString().slice(0, 10), due_date: '', notes: '',
    },
  },

  returns: {
    service: borrowsService,
    queryKey: ['library-returns'],
    createLabel: null,
    creatable: false,
    allowEdit: false,
    deletable: false,
    subtitle: 'Mark borrowed books as returned and update loan status',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'book', label: 'Book', accessor: 'book' },
      { key: 'borrower_name', label: 'Borrower', accessor: 'borrower_name' },
      { key: 'due_date', label: 'Due', accessor: 'due_date' },
      { key: 'returned_date', label: 'Returned', accessor: 'returned_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [],
    emptyForm: {},
    rowActions: [
      { key: 'return', label: 'Return', action: 'returnBook', show: (row) => row.status === 'borrowed' || row.status === 'overdue' },
      { key: 'return-damaged', label: 'Return Damaged', action: 'returnBook', variant: 'warning', payload: () => ({ condition: 'damaged' }), show: (row) => row.status === 'borrowed' || row.status === 'overdue' },
      { key: 'mark-lost', label: 'Mark Lost', action: 'markLost', show: (row) => row.status === 'borrowed' || row.status === 'overdue' },
    ],
  },

  library_fines: {
    service: libraryFinesService,
    queryKey: ['library-fines'],
    createLabel: null,
    creatable: false,
    allowEdit: false,
    deletable: false,
    subtitle: 'Outstanding fines on overdue or lost books',
    backLink: { to: '/school-admin/library', label: 'Library' },
    columns: [
      { key: 'borrower_name', label: 'Borrower', accessor: 'borrower_name' },
      { key: 'book_title', label: 'Book', accessor: 'book_title' },
      { key: 'amount', label: 'Fine (UGX)', accessor: 'amount' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [],
    emptyForm: {},
    rowActions: [
      { key: 'mark-paid', label: 'Mark Paid', action: 'markPaid', prompt: { title: 'Record payment reference', input: 'text', field: 'payment_reference', inputLabel: 'Receipt or payment reference', inputRequired: true }, show: (row) => row.status === 'pending' },
      { key: 'waive', label: 'Waive', action: 'waive', prompt: { title: 'Reason for waiving fine', input: 'text', field: 'reason', inputLabel: 'Reason', inputRequired: true }, show: (row) => row.status === 'pending' },
    ],
  },

  // ── Hostel ──────────────────────────────────────────────────────────────
  rooms: {
    service: roomsService,
    queryKey: ['hostel-rooms'],
    createLabel: 'Add Room',
    subtitle: 'Hostel rooms, capacity, and availability',
    backLink: { to: '/school-admin/hostel', label: 'Hostels' },
    columns: [
      { key: 'hostel', label: 'Hostel', accessor: 'hostel' },
      { key: 'room_number', label: 'Room', accessor: 'room_number', sortable: true },
      { key: 'capacity', label: 'Capacity', accessor: 'capacity' },
      { key: 'occupied', label: 'Occupied', accessor: 'occupied' },
      { key: 'is_available', label: 'Available', render: (row) => yesNo(row.is_available) },
    ],
    formFields: [
      { name: 'hostel', label: 'Hostel', type: 'select', required: true, optionsFrom: 'hostels' },
      { name: 'room_number', label: 'Room Number', required: true },
      { name: 'floor', label: 'Floor', type: 'number' },
      { name: 'capacity', label: 'Capacity', type: 'number', required: true },
      { name: 'room_type', label: 'Type', type: 'select', options: [
        { value: 'single', label: 'Single' },
        { value: 'double', label: 'Double' },
        { value: 'dormitory', label: 'Dormitory' },
      ] },
      { name: 'is_available', label: 'Available', type: 'checkbox', checkboxLabel: 'Room is available' },
    ],
    emptyForm: {
      hostel: '', room_number: '', floor: 1, capacity: 4,
      room_type: 'dormitory', is_available: true,
    },
  },

  room_allocation: {
    service: allocationsService,
    queryKey: ['hostel-allocations'],
    createLabel: 'Allocate Room',
    subtitle: 'Assign students to hostel rooms',
    backLink: { to: '/school-admin/hostel', label: 'Hostels' },
    columns: [
      { key: 'student', label: 'Student', accessor: 'student' },
      { key: 'room', label: 'Room', accessor: 'room' },
      { key: 'start_date', label: 'From', accessor: 'start_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'room', label: 'Room', type: 'select', required: true, optionsFrom: 'rooms' },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'end_date', label: 'End Date', type: 'date' },
      { name: 'bed_number', label: 'Bed Number' },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'active', label: 'Active' },
        { value: 'vacated', label: 'Vacated' },
      ] },
    ],
    emptyForm: {
      student: '', room: '',
      start_date: new Date().toISOString().slice(0, 10),
      end_date: '', bed_number: '', status: 'active',
    },
  },

  // ── Transport ───────────────────────────────────────────────────────────
  routes: {
    service: routesService,
    queryKey: ['transport-routes'],
    createLabel: 'Add Route',
    subtitle: 'Bus routes, stops, and schedules',
    backLink: { to: '/school-admin/transport', label: 'Transport' },
    columns: [
      { key: 'name', label: 'Route', accessor: 'name', sortable: true },
      { key: 'start_point', label: 'Start', accessor: 'start_point' },
      { key: 'end_point', label: 'End', accessor: 'end_point' },
      { key: 'departure_time', label: 'Departs', accessor: 'departure_time' },
      { key: 'fee', label: 'Fee (UGX)', accessor: 'fee' },
    ],
    formFields: [
      { name: 'name', label: 'Route Name', required: true },
      { name: 'start_point', label: 'Start Point', required: true },
      { name: 'end_point', label: 'End Point', required: true },
      { name: 'departure_time', label: 'Departure Time', type: 'time', required: true },
      { name: 'arrival_time', label: 'Arrival Time', type: 'time', required: true },
      { name: 'fee', label: 'Monthly Fee (UGX)', type: 'number' },
    ],
    emptyForm: {
      name: '', start_point: '', end_point: '',
      departure_time: '', arrival_time: '', fee: 0,
    },
  },

  student_transport_assignment: {
    service: studentTransportService,
    queryKey: ['student-transport'],
    createLabel: 'Assign Student',
    subtitle: 'Assign students to transport routes and pickup points',
    backLink: { to: '/school-admin/transport', label: 'Transport' },
    columns: [
      { key: 'student', label: 'Student', accessor: 'student' },
      { key: 'route', label: 'Route', accessor: 'route' },
      { key: 'pickup_point', label: 'Pickup', accessor: 'pickup_point' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'student', label: 'Student', type: 'select', required: true, optionsFrom: 'students' },
      { name: 'route', label: 'Route', type: 'select', required: true, optionsFrom: 'routes' },
      { name: 'pickup_point', label: 'Pickup Point', required: true },
      { name: 'dropoff_point', label: 'Drop-off Point', required: true },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'active', label: 'Active' },
        { value: 'inactive', label: 'Inactive' },
      ] },
    ],
    emptyForm: {
      student: '', route: '', pickup_point: '', dropoff_point: '',
      start_date: new Date().toISOString().slice(0, 10), status: 'active',
    },
  },

  // ── Inventory ───────────────────────────────────────────────────────────
  stock_movement: {
    service: stockMovementsService,
    queryKey: ['stock-movements'],
    createLabel: 'Record Movement',
    subtitle: 'Stock in, out, and adjustment entries',
    backLink: { to: '/school-admin/inventory', label: 'Inventory' },
    columns: [
      { key: 'item', label: 'Item', accessor: 'item' },
      { key: 'movement_type', label: 'Type', accessor: 'movement_type' },
      { key: 'quantity', label: 'Qty', accessor: 'quantity' },
      { key: 'reference', label: 'Reference', accessor: 'reference' },
    ],
    formFields: [
      { name: 'item', label: 'Item', type: 'select', required: true, optionsFrom: 'items' },
      { name: 'movement_type', label: 'Movement Type', type: 'select', required: true, options: [
        { value: 'in', label: 'Stock In' },
        { value: 'out', label: 'Stock Out' },
        { value: 'adjustment', label: 'Adjustment' },
      ] },
      { name: 'quantity', label: 'Quantity', type: 'number', required: true },
      { name: 'reference', label: 'Reference' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { item: '', movement_type: 'in', quantity: '', reference: '', notes: '' },
  },

  purchase_orders: {
    service: procurementsService,
    queryKey: ['purchase-orders'],
    createLabel: 'Create Order',
    subtitle: 'Purchase orders and procurement requests',
    backLink: { to: '/school-admin/inventory', label: 'Inventory' },
    columns: [
      { key: 'title', label: 'Order', accessor: 'title', sortable: true },
      { key: 'supplier', label: 'Supplier', accessor: 'supplier' },
      { key: 'order_date', label: 'Ordered', accessor: 'order_date' },
      { key: 'total_cost', label: 'Total (UGX)', accessor: 'total_cost' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'title', label: 'Order Title', required: true },
      { name: 'supplier', label: 'Supplier', required: true },
      { name: 'order_date', label: 'Order Date', type: 'date', required: true },
      { name: 'expected_delivery', label: 'Expected Delivery', type: 'date' },
      { name: 'total_cost', label: 'Total Cost (UGX)', type: 'number', required: true },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'draft', label: 'Draft' },
        { value: 'ordered', label: 'Ordered' },
        { value: 'received', label: 'Received' },
        { value: 'cancelled', label: 'Cancelled' },
      ] },
    ],
    emptyForm: {
      title: '', supplier: '',
      order_date: new Date().toISOString().slice(0, 10),
      expected_delivery: '', total_cost: '', status: 'draft',
    },
  },

  suppliers: {
    service: procurementsService,
    queryKey: ['suppliers'],
    createLabel: 'Add Supplier Record',
    subtitle: 'Suppliers referenced on purchase orders',
    backLink: { to: '/school-admin/inventory', label: 'Inventory' },
    columns: [
      { key: 'supplier', label: 'Supplier', accessor: 'supplier', sortable: true },
      { key: 'title', label: 'Order', accessor: 'title' },
      { key: 'order_date', label: 'Last Order', accessor: 'order_date' },
      { key: 'total_cost', label: 'Amount (UGX)', accessor: 'total_cost' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'title', label: 'Reference Order', required: true },
      { name: 'supplier', label: 'Supplier Name', required: true },
      { name: 'order_date', label: 'Order Date', type: 'date', required: true },
      { name: 'total_cost', label: 'Order Value (UGX)', type: 'number', required: true },
    ],
    emptyForm: {
      title: '', supplier: '',
      order_date: new Date().toISOString().slice(0, 10), total_cost: '',
    },
  },

  // ── HR ──────────────────────────────────────────────────────────────────
  leave_requests: {
    service: leavesService,
    queryKey: ['leave-requests'],
    createLabel: 'Request Leave',
    allowEdit: false,
    deletable: false,
    subtitle: 'Staff leave requests and approvals',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff', accessor: 'staff_name' },
      { key: 'leave_type_name', label: 'Type', accessor: 'leave_type_name' },
      { key: 'start_date', label: 'From', accessor: 'start_date' },
      { key: 'end_date', label: 'To', accessor: 'end_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'leave_type', label: 'Leave Type', type: 'select', required: true, options: [
        { value: 'annual', label: 'Annual' },
        { value: 'sick', label: 'Sick' },
        { value: 'maternity', label: 'Maternity' },
        { value: 'paternity', label: 'Paternity' },
        { value: 'unpaid', label: 'Unpaid' },
        { value: 'other', label: 'Other' },
      ] },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'end_date', label: 'End Date', type: 'date', required: true },
      { name: 'reason', label: 'Reason', type: 'textarea', required: true },
    ],
    emptyForm: {
      staff: '', leave_type: 'annual', start_date: '', end_date: '', reason: '',
    },
    rowActions: [
      { key: 'approve', label: 'Approve', action: 'approve', variant: 'primary', show: (row) => row.status === 'pending' },
      { key: 'reject', label: 'Reject', action: 'reject', prompt: { title: 'Reject leave request', input: 'text', field: 'reason', inputLabel: 'Reason for rejection', inputRequired: true }, show: (row) => row.status === 'pending' },
      { key: 'withdraw', label: 'Withdraw', action: 'withdraw', show: (row) => row.status === 'pending' },
    ],
  },

  performance_reviews: {
    service: performanceReviewsService,
    queryKey: ['performance-reviews'],
    createLabel: 'New Review',
    subtitle: 'Staff performance reviews and ratings',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff', accessor: 'staff_name' },
      { key: 'review_period_start', label: 'From', accessor: 'review_period_start' },
      { key: 'review_period_end', label: 'To', accessor: 'review_period_end' },
      { key: 'overall_rating', label: 'Rating', accessor: 'overall_rating' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'review_period_start', label: 'Period Start', type: 'date', required: true },
      { name: 'review_period_end', label: 'Period End', type: 'date', required: true },
      { name: 'overall_rating', label: 'Overall Rating', type: 'number', required: true },
      { name: 'strengths', label: 'Strengths', type: 'textarea' },
      { name: 'areas_for_improvement', label: 'Areas for Improvement', type: 'textarea' },
      { name: 'goals', label: 'Goals', type: 'textarea' },
    ],
    emptyForm: {
      staff: '', review_period_start: '', review_period_end: '',
      overall_rating: '', strengths: '', areas_for_improvement: '', goals: '',
    },
    rowActions: [
      { key: 'submit', label: 'Submit Review', action: 'submit', variant: 'primary', show: (row) => row.status === 'draft' },
      { key: 'acknowledge', label: 'Acknowledge', action: 'acknowledge', show: (row) => row.status === 'submitted' },
    ],
  },

  leave_types: {
    service: leaveTypesService,
    queryKey: ['hr-leave-types'],
    createLabel: 'Add Leave Type',
    subtitle: 'Configure school-specific leave categories and annual limits',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'name', label: 'Leave type', accessor: 'name', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'max_days_per_year', label: 'Annual limit', accessor: 'max_days_per_year' },
      { key: 'is_paid', label: 'Paid', render: (row) => yesNo(row.is_paid) },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'name', label: 'Name', required: true },
      { name: 'code', label: 'Code' },
      { name: 'description', label: 'Description', type: 'textarea' },
      { name: 'max_days_per_year', label: 'Maximum Days Per Year (0 = unlimited)', type: 'number' },
      { name: 'is_paid', label: 'Paid Leave', type: 'checkbox' },
      { name: 'requires_approval', label: 'Requires Approval', type: 'checkbox' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    emptyForm: { name: '', code: '', description: '', max_days_per_year: 0, is_paid: true, requires_approval: true, is_active: true },
  },

  positions: {
    service: hrPositionsService,
    queryKey: ['hr-positions'],
    createLabel: 'Add Position',
    subtitle: 'Maintain school job titles and their department links',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'title', label: 'Position', accessor: 'title', sortable: true },
      { key: 'code', label: 'Code', accessor: 'code' },
      { key: 'department_name', label: 'Department', accessor: 'department_name' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'title', label: 'Position Title', required: true },
      { name: 'code', label: 'Code' },
      { name: 'department', label: 'Department', type: 'select', optionsFrom: 'departments' },
      { name: 'description', label: 'Description', type: 'textarea' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    emptyForm: { title: '', code: '', department: '', description: '', is_active: true },
  },

  staff_contracts: {
    service: staffContractsService,
    queryKey: ['hr-contracts'],
    createLabel: 'Add Contract',
    subtitle: 'Record employment agreement dates and status. Salary remains restricted to authorized payroll roles.',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'contract_type', label: 'Type', accessor: 'contract_type' },
      { key: 'position_title', label: 'Position', accessor: 'position_title' },
      { key: 'start_date', label: 'Start', accessor: 'start_date' },
      { key: 'end_date', label: 'End', accessor: 'end_date' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'position', label: 'Position', type: 'select', optionsFrom: 'positions' },
      { name: 'contract_type', label: 'Contract Type', type: 'select', options: [
        { value: 'permanent', label: 'Permanent' }, { value: 'fixed_term', label: 'Fixed Term' },
        { value: 'probation', label: 'Probation' }, { value: 'contract', label: 'Contract' },
      ] },
      { name: 'start_date', label: 'Start Date', type: 'date', required: true },
      { name: 'end_date', label: 'End Date', type: 'date' },
      { name: 'currency', label: 'Currency' },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'active', label: 'Active' }, { value: 'expired', label: 'Expired' }, { value: 'terminated', label: 'Terminated' },
      ] },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { staff: '', position: '', contract_type: 'permanent', start_date: '', end_date: '', currency: 'UGX', status: 'active', notes: '' },
  },

  staff_discipline: {
    service: staffDisciplineService,
    queryKey: ['hr-discipline'],
    createLabel: 'Record Case',
    subtitle: 'Restricted, auditable staff conduct records',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'incident_date', label: 'Date', accessor: 'incident_date' },
      { key: 'category', label: 'Category', accessor: 'category' },
      { key: 'severity', label: 'Severity', accessor: 'severity' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'incident_date', label: 'Incident Date', type: 'date', required: true },
      { name: 'category', label: 'Category', required: true },
      { name: 'severity', label: 'Severity', type: 'select', options: [
        { value: 'low', label: 'Low' }, { value: 'medium', label: 'Medium' }, { value: 'high', label: 'High' },
      ] },
      { name: 'description', label: 'Description', type: 'textarea', required: true },
      { name: 'action_taken', label: 'Action Taken', type: 'textarea' },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'open', label: 'Open' }, { value: 'resolved', label: 'Resolved' }, { value: 'closed', label: 'Closed' },
      ] },
    ],
    emptyForm: { staff: '', incident_date: '', category: '', severity: 'low', description: '', action_taken: '', status: 'open' },
  },

  staff_qualifications: {
    service: staffQualificationsService,
    queryKey: ['hr-qualifications'],
    createLabel: 'Add Qualification',
    subtitle: 'Record verified staff training and qualifications',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'qualification_type', label: 'Qualification', accessor: 'qualification_type' },
      { key: 'institution', label: 'Institution', accessor: 'institution' },
      { key: 'field_of_study', label: 'Field', accessor: 'field_of_study' },
      { key: 'year_obtained', label: 'Year', accessor: 'year_obtained' },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'qualification_type', label: 'Qualification Type', required: true },
      { name: 'institution', label: 'Institution', required: true },
      { name: 'field_of_study', label: 'Field of Study' },
      { name: 'year_obtained', label: 'Year Obtained', type: 'number' },
      { name: 'certificate_number', label: 'Certificate Number' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { staff: '', qualification_type: '', institution: '', field_of_study: '', year_obtained: '', certificate_number: '', notes: '' },
  },

  staff_documents: {
    service: staffDocumentsService,
    queryKey: ['hr-documents'],
    createLabel: 'Add Document Record',
    subtitle: 'Track staff document metadata. File upload and private download are not enabled in this screen.',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'document_type', label: 'Type', accessor: 'document_type' },
      { key: 'title', label: 'Document', accessor: 'title' },
      { key: 'expiry_date', label: 'Expiry', accessor: 'expiry_date' },
      { key: 'has_file', label: 'File stored', render: (row) => yesNo(row.has_file) },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'document_type', label: 'Document Type', required: true },
      { name: 'title', label: 'Title', required: true },
      { name: 'issue_date', label: 'Issue Date', type: 'date' },
      { name: 'expiry_date', label: 'Expiry Date', type: 'date' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { staff: '', document_type: '', title: '', issue_date: '', expiry_date: '', notes: '' },
  },

  work_schedules: {
    service: workSchedulesService,
    queryKey: ['hr-work-schedules'],
    createLabel: 'Add Work Schedule',
    subtitle: 'Maintain employee weekly working hours',
    backLink: { to: '/school-admin/hr', label: 'HR' },
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'day_of_week', label: 'Day', accessor: 'day_of_week' },
      { key: 'start_time', label: 'From', accessor: 'start_time' },
      { key: 'end_time', label: 'To', accessor: 'end_time' },
      { key: 'is_active', label: 'Active', render: (row) => yesNo(row.is_active) },
    ],
    formFields: [
      { name: 'staff', label: 'Staff', type: 'select', required: true, optionsFrom: 'staff' },
      { name: 'day_of_week', label: 'Day', type: 'select', options: [
        { value: 'monday', label: 'Monday' }, { value: 'tuesday', label: 'Tuesday' }, { value: 'wednesday', label: 'Wednesday' },
        { value: 'thursday', label: 'Thursday' }, { value: 'friday', label: 'Friday' }, { value: 'saturday', label: 'Saturday' }, { value: 'sunday', label: 'Sunday' },
      ] },
      { name: 'start_time', label: 'Start Time', type: 'time', required: true },
      { name: 'end_time', label: 'End Time', type: 'time', required: true },
      { name: 'effective_from', label: 'Effective From', type: 'date' },
      { name: 'effective_to', label: 'Effective To', type: 'date' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
      { name: 'notes', label: 'Notes', type: 'textarea' },
    ],
    emptyForm: { staff: '', day_of_week: 'monday', start_time: '08:00', end_time: '17:00', effective_from: '', effective_to: '', is_active: true, notes: '' },
  },

  leave_balances: {
    service: leaveBalancesService,
    queryKey: ['hr-leave-balances'],
    creatable: false,
    allowEdit: false,
    deletable: false,
    readOnly: true,
    subtitle: 'Read-only leave balances, updated through approved leave workflows',
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'leave_type_name', label: 'Leave type', accessor: 'leave_type_name' },
      { key: 'year', label: 'Year', accessor: 'year' },
      { key: 'allocated_days', label: 'Allocated', accessor: 'allocated_days' },
      { key: 'used_days', label: 'Used', accessor: 'used_days' },
      { key: 'adjusted_days', label: 'Adjustment', accessor: 'adjusted_days' },
    ],
    formFields: [], emptyForm: {},
  },

  employment_history: {
    service: employmentHistoryService,
    queryKey: ['hr-employment-history'],
    creatable: false,
    allowEdit: false,
    deletable: false,
    readOnly: true,
    subtitle: 'Read-only employment history generated by HR workflows',
    columns: [
      { key: 'staff_name', label: 'Staff member', accessor: 'staff_name' },
      { key: 'effective_date', label: 'Effective Date', accessor: 'effective_date' },
      { key: 'change_type', label: 'Change', accessor: 'change_type' },
      { key: 'previous_value', label: 'Previous', accessor: 'previous_value' },
      { key: 'new_value', label: 'New', accessor: 'new_value' },
      { key: 'reason', label: 'Reason', accessor: 'reason' },
    ],
    formFields: [], emptyForm: {},
  },

  hr_reports: redirectEntry('/school-admin/reports', 'HR report export is available through the report API.', { to: '/school-admin/hr', label: 'HR' }),
  hr_analytics: redirectEntry('/school-admin/hr', 'HR analytics summary and leave trends.', { to: '/school-admin/hr', label: 'HR' }),

  // ── Communication ───────────────────────────────────────────────────────
  sms_communication: {
    service: smsService,
    queryKey: ['sms-messages'],
    createLabel: 'Send SMS',
    subtitle: 'SMS messages to parents and staff',
    deletable: true,
    allowBulkDelete: true,
    bulkDeleteLabel: 'Delete All SMS',
    backLink: { to: '/school-admin/communication', label: 'Communication' },
    columns: [
      { key: 'recipient_phone', label: 'Phone', accessor: 'recipient_phone' },
      { key: 'message', label: 'Message', accessor: 'message' },
      { key: 'status', label: 'Status', accessor: 'status' },
      { key: 'sent_at', label: 'Sent', accessor: 'sent_at' },
    ],
    formFields: [
      { name: 'recipient_phone', label: 'Recipient Phone', required: true },
      { name: 'message', label: 'Message', type: 'textarea', required: true },
    ],
    emptyForm: { recipient_phone: '', message: '' },
  },

  email_templates: {
    service: emailsService,
    queryKey: ['email-messages'],
    createLabel: 'Compose Email',
    subtitle: 'Email templates and outbound messages',
    deletable: true,
    allowBulkDelete: true,
    bulkDeleteLabel: 'Delete All Emails',
    backLink: { to: '/school-admin/communication', label: 'Communication' },
    columns: [
      { key: 'recipient_email', label: 'Recipient', accessor: 'recipient_email' },
      { key: 'subject', label: 'Subject', accessor: 'subject', sortable: true },
      { key: 'status', label: 'Status', accessor: 'status' },
      { key: 'sent_at', label: 'Sent', accessor: 'sent_at' },
    ],
    formFields: [
      { name: 'recipient_email', label: 'Recipient Email', type: 'email', required: true },
      { name: 'subject', label: 'Subject', required: true },
      { name: 'body', label: 'Body', type: 'textarea', required: true },
    ],
    emptyForm: { recipient_email: '', subject: '', body: '' },
  },

  broadcast_messaging: {
    service: broadcastsService,
    queryKey: ['broadcasts'],
    createLabel: 'New Broadcast',
    subtitle: 'Multi-channel broadcast messages via email, SMS, or WhatsApp',
    deletable: true,
    allowBulkDelete: true,
    bulkDeleteLabel: 'Delete All Broadcasts',
    backLink: { to: '/school-admin/communication', label: 'Communication' },
    columns: [
      { key: 'title', label: 'Title', accessor: 'title', sortable: true },
      { key: 'status', label: 'Status', accessor: 'status' },
      { key: 'recipient_count', label: 'Recipients', accessor: 'recipient_count' },
      { key: 'sent_at', label: 'Sent', accessor: 'sent_at' },
    ],
    formFields: [
      { name: 'title', label: 'Title', required: true },
      { name: 'message', label: 'Message', type: 'textarea', required: true },
      { name: 'channels', label: 'Delivery Channels', type: 'multiselect', options: [
        { value: 'email', label: 'Email' },
        { value: 'sms', label: 'SMS' },
        { value: 'whatsapp', label: 'WhatsApp' },
      ] },
    ],
    emptyForm: { title: '', message: '', channels: ['email'], status: 'draft' },
    rowActions: [
      {
        key: 'send',
        label: 'Send Now',
        variant: 'primary',
        show: (row) => row.status === 'draft' || row.status === 'scheduled',
        action: 'send',
        confirmText: (row) => {
          const channels = Array.isArray(row.channels) && row.channels.length
            ? row.channels
            : ['email'];
          return `Send "${row.title}" via ${channels.join(', ')}?`;
        },
        confirmTextButton: 'Yes, send now',
      },
    ],
  },

  notifications: {
    service: notificationsService,
    queryKey: ['school-notifications'],
    createLabel: 'Send Notification',
    subtitle: 'In-app notifications — primarily read and managed from the feed',
    deletable: true,
    allowBulkDelete: true,
    bulkDeleteLabel: 'Delete All Notifications',
    columns: [
      { key: 'title', label: 'Title', accessor: 'title', sortable: true },
      { key: 'message', label: 'Message', accessor: 'message' },
      {
        key: 'is_read',
        label: 'Read',
        render: (row) => (row.is_read
          ? <span className="badge text-bg-success-subtle border text-success">Read</span>
          : <span className="badge text-bg-warning-subtle border text-warning">Unread</span>),
      },
    ],
    formFields: [
      { name: 'title', label: 'Title', required: true },
      { name: 'message', label: 'Message', type: 'textarea', required: true },
    ],
    emptyForm: { title: '', message: '' },
  },

  // ── Support ─────────────────────────────────────────────────────────────
  support_tickets: {
    service: supportTicketsService,
    queryKey: ['support-tickets'],
    createLabel: 'Open Ticket',
    subtitle: 'Support tickets and help requests',
    backLink: { to: '/school-admin/support', label: 'Support' },
    columns: [
      { key: 'ticket_number', label: 'Ticket #', accessor: 'ticket_number', sortable: true },
      { key: 'subject', label: 'Subject', accessor: 'subject' },
      { key: 'category', label: 'Category', accessor: 'category' },
      { key: 'priority', label: 'Priority', accessor: 'priority' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'subject', label: 'Subject', required: true },
      { name: 'description', label: 'Description', type: 'textarea', required: true },
      { name: 'category', label: 'Category', type: 'select', options: [
        { value: 'technical', label: 'Technical' },
        { value: 'billing', label: 'Billing' },
        { value: 'academic', label: 'Academic' },
        { value: 'general', label: 'General' },
      ] },
      { name: 'priority', label: 'Priority', type: 'select', options: [
        { value: 'low', label: 'Low' },
        { value: 'medium', label: 'Medium' },
        { value: 'high', label: 'High' },
      ] },
    ],
    emptyForm: { subject: '', description: '', category: 'general', priority: 'medium' },
  },

  ticket_replies: {
    service: ticketRepliesService,
    queryKey: ['ticket-replies'],
    createLabel: 'Add Reply',
    subtitle: 'Replies and updates on support tickets',
    backLink: { to: '/school-admin/support', label: 'Support' },
    columns: [
      { key: 'ticket', label: 'Ticket', accessor: 'ticket' },
      { key: 'message', label: 'Message', accessor: 'message' },
      { key: 'is_internal', label: 'Internal', render: (row) => yesNo(row.is_internal) },
    ],
    formFields: [
      { name: 'ticket', label: 'Ticket', type: 'select', required: true, optionsFrom: 'tickets' },
      { name: 'message', label: 'Reply', type: 'textarea', required: true },
      { name: 'is_internal', label: 'Internal Note', type: 'checkbox', checkboxLabel: 'Internal note (not visible to submitter)' },
    ],
    emptyForm: { ticket: '', message: '', is_internal: false },
  },

  // ── Events ──────────────────────────────────────────────────────────────
  event_management: {
    service: eventsService,
    queryKey: ['events'],
    createLabel: 'Create Event',
    subtitle: 'School events, venues, and schedules',
    backLink: { to: '/school-admin/events', label: 'Events' },
    columns: [
      { key: 'title', label: 'Event', accessor: 'title', sortable: true },
      { key: 'start_date', label: 'Starts', accessor: 'start_date' },
      { key: 'location', label: 'Location', accessor: 'location' },
      { key: 'status', label: 'Status', accessor: 'status' },
      {
        key: 'is_registration_open',
        label: 'Registration',
        render: (row) => yesNo(row.is_registration_open),
      },
    ],
    formFields: [
      { name: 'title', label: 'Event Title', required: true },
      { name: 'description', label: 'Description', type: 'textarea' },
      { name: 'location', label: 'Location' },
      { name: 'start_date', label: 'Start', type: 'datetime-local', required: true },
      { name: 'end_date', label: 'End', type: 'datetime-local', required: true },
      { name: 'target_audience', label: 'Audience', type: 'select', options: [
        { value: 'all', label: 'Everyone' },
        { value: 'students', label: 'Students' },
        { value: 'parents', label: 'Parents' },
        { value: 'staff', label: 'Staff' },
      ] },
      { name: 'is_registration_open', label: 'Registration Open', type: 'checkbox', checkboxLabel: 'Allow registrations' },
    ],
    emptyForm: {
      title: '', description: '', location: '', start_date: '', end_date: '',
      target_audience: 'all', is_registration_open: true,
    },
  },

  event_registration: {
    service: eventRegistrationsService,
    queryKey: ['event-registrations'],
    createLabel: 'Register Attendee',
    subtitle: 'Event registrations for students and guests',
    backLink: { to: '/school-admin/events', label: 'Events' },
    columns: [
      { key: 'event', label: 'Event', accessor: 'event' },
      { key: 'registrant_name', label: 'Name', accessor: 'registrant_name', sortable: true },
      { key: 'student', label: 'Student', accessor: 'student' },
      { key: 'status', label: 'Status', accessor: 'status' },
    ],
    formFields: [
      { name: 'event', label: 'Event', type: 'select', required: true, optionsFrom: 'events' },
      { name: 'student', label: 'Student', type: 'select', optionsFrom: 'students' },
      { name: 'registrant_name', label: 'Registrant Name', required: true },
      { name: 'registrant_email', label: 'Email' },
      { name: 'registrant_phone', label: 'Phone' },
      { name: 'status', label: 'Status', type: 'select', options: [
        { value: 'registered', label: 'Registered' },
        { value: 'attended', label: 'Attended' },
        { value: 'cancelled', label: 'Cancelled' },
      ] },
    ],
    emptyForm: {
      event: '', student: '', registrant_name: '',
      registrant_email: '', registrant_phone: '', status: 'registered',
    },
  },
};

export default ENTITY_REGISTRY_EXTRAS;
