import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import { TenantProvider } from './context/TenantContext';
import ProtectedRoute from './components/ProtectedRoute';

const AuthLayout = lazy(() => import('./layouts/AuthLayout'));
const OnboardingLayout = lazy(() => import('./layouts/OnboardingLayout'));
const SuperAdminLayout = lazy(() => import('./layouts/SuperAdminLayout'));
const SchoolAdminLayout = lazy(() => import('./layouts/SchoolAdminLayout'));

const Login = lazy(() => import('./pages/auth/Login'));
const Register = lazy(() => import('./pages/auth/Register'));
const RegistrationWelcome = lazy(() => import('./pages/auth/RegistrationWelcome'));
const ForgotPassword = lazy(() => import('./pages/auth/ForgotPassword'));
const ResetPassword = lazy(() => import('./pages/auth/ResetPassword'));
const NewPassword = lazy(() => import('./pages/auth/NewPassword'));

const SuperAdminDashboard = lazy(() => import('./pages/super-admin/Dashboard'));
const Schools = lazy(() => import('./pages/super-admin/Schools'));
const SchoolDetail = lazy(() => import('./pages/super-admin/SchoolDetail'));
const PlansAndSubscriptions = lazy(() => import('./pages/super-admin/PlansAndSubscriptions'));
const BillingOperations = lazy(() => import('./pages/super-admin/BillingOperations'));
const Analytics = lazy(() => import('./pages/super-admin/Analytics'));
const AuditLogs = lazy(() => import('./pages/super-admin/AuditLogs'));
const Broadcast = lazy(() => import('./pages/super-admin/Broadcast'));
const SuperAdminSettings = lazy(() => import('./pages/super-admin/Settings'));
const PlanEditor = lazy(() => import('./pages/super-admin/PlanEditor'));
const NotificationsTodos = lazy(() => import('./pages/super-admin/NotificationsTodos'));
const Advertise = lazy(() => import('./pages/super-admin/Advertise'));

const SchoolAdminDashboard = lazy(() => import('./pages/school-admin/Dashboard'));
const PlanUpgrade = lazy(() => import('./pages/school-admin/PlanUpgrade'));
const Students = lazy(() => import('./pages/school-admin/Students'));
const StudentWorkspace = lazy(() => import('./pages/school-admin/StudentWorkspace'));
const Parents = lazy(() => import('./pages/school-admin/Parents'));
const ParentWorkspace = lazy(() => import('./pages/school-admin/ParentWorkspace'));
const Terms = lazy(() => import('./pages/school-admin/Terms'));
const SubjectAssignments = lazy(() => import('./pages/school-admin/SubjectAssignments'));
const Assignments = lazy(() => import('./pages/school-admin/Assignments'));
const Grading = lazy(() => import('./pages/school-admin/Grading'));
const GradeCalculation = lazy(() => import('./pages/school-admin/GradeCalculation'));
const Staff = lazy(() => import('./pages/school-admin/Staff'));
const Classes = lazy(() => import('./pages/school-admin/Classes'));
const ClassDetail = lazy(() => import('./pages/school-admin/ClassDetail'));
const Attendance = lazy(() => import('./pages/school-admin/Attendance'));
const MarksEntry = lazy(() => import('./pages/school-admin/MarksEntry'));
const MarksApproval = lazy(() => import('./pages/school-admin/MarksApproval'));
const ExaminationResults = lazy(() => import('./pages/school-admin/ExaminationResults'));
const Assessments = lazy(() => import('./pages/school-admin/Assessments'));
const LessonAttendance = lazy(() => import('./pages/school-admin/LessonAttendance'));
const AttendanceSessions = lazy(() => import('./pages/school-admin/AttendanceSessions'));
const TeacherWorkspace = lazy(() => import('./pages/school-admin/TeacherWorkspace'));
const HoDWorkspace = lazy(() => import('./pages/school-admin/HoDWorkspace'));
const DoSWorkspace = lazy(() => import('./pages/school-admin/DoSWorkspace'));
const ClassTeacherWorkspace = lazy(() => import('./pages/school-admin/ClassTeacherWorkspace'));
const Finance = lazy(() => import('./pages/school-admin/Finance'));
const BursarWorkspace = lazy(() => import('./pages/school-admin/BursarWorkspace'));
const AssistantBursarWorkspace = lazy(() => import('./pages/school-admin/AssistantBursarWorkspace'));
const FinanceApproval = lazy(() => import('./pages/school-admin/FinanceApproval'));
const FinanceAnalytics = lazy(() => import('./pages/school-admin/FinanceAnalytics'));
const FinanceReports = lazy(() => import('./pages/school-admin/FinanceReports'));
const ParentFeeStatements = lazy(() => import('./pages/school-admin/ParentFeeStatements'));
const FinanceBilling = lazy(() => import('./pages/school-admin/FinanceBilling'));
const AcademicReportCards = lazy(() => import('./pages/school-admin/AcademicReportCards'));
const DoSOps = lazy(() => import('./pages/school-admin/DoSOps'));
const Library = lazy(() => import('./pages/school-admin/Library'));
const Hostel = lazy(() => import('./pages/school-admin/Hostel'));
const Transport = lazy(() => import('./pages/school-admin/Transport'));
const Inventory = lazy(() => import('./pages/school-admin/Inventory'));
const HR = lazy(() => import('./pages/school-admin/HR'));
const HRStaffs = lazy(() => import('./pages/school-admin/HRStaffs'));
const StaffWorkspace = lazy(() => import('./pages/school-admin/StaffWorkspace'));
const Payroll = lazy(() => import('./pages/school-admin/Payroll'));
const Reports = lazy(() => import('./pages/school-admin/Reports'));
const Communication = lazy(() => import('./pages/school-admin/Communication'));
const SchoolAdminSettings = lazy(() => import('./pages/school-admin/Settings'));
const PermissionSettings = lazy(() => import('./pages/school-admin/PermissionSettings'));
const DualRolesSettings = lazy(() => import('./pages/school-admin/DualRolesSettings'));
const SchoolBoundarySettings = lazy(() => import('./pages/school-admin/SchoolBoundarySettings'));
const StaffSignInSettings = lazy(() => import('./pages/school-admin/StaffSignInSettings'));
const StaffAttendance = lazy(() => import('./pages/school-admin/StaffAttendance'));
const SchoolPlansAndSubscriptions = lazy(() => import('./pages/school-admin/PlansAndSubscriptions'));
const UserAccounts = lazy(() => import('./pages/school-admin/UserAccounts'));
const Campuses = lazy(() => import('./pages/school-admin/Campuses'));
const TimetableWizard = lazy(() => import('./pages/school-admin/TimetableWizard'));
const ResultsAccessPolicyPage = lazy(() => import('./pages/school-admin/ResultsAccessPolicy'));
const ParentAcademics = lazy(() => import('./pages/school-admin/ParentAcademics'));
import { SCHOOL_PORTAL_ROLES } from './config/schoolRoles';

const Profile = lazy(() => import('./pages/shared/Profile'));
const Notifications = lazy(() => import('./pages/shared/Notifications'));
const PendingApproval = lazy(() => import('./pages/shared/PendingApproval'));
const Maintenance = lazy(() => import('./pages/shared/Maintenance'));
import { MaintenanceProvider } from './context/MaintenanceContext';
import FeatureGate from './components/FeatureGate';
import AppToaster from './components/AppToaster';
import CookieConsent from './components/CookieConsent';
import { SCHOOL_ROUTE_FEATURES } from './config/featureRoutes';
import { renderModuleHubRoutes, renderChildSubRoutes } from './config/schoolAdminRoutes';
import { ApexLoader } from './components/ApexLoader';
const HomeEntry = lazy(() => import('./pages/landing/HomeEntry'));
const TermsPage = lazy(() => import('./pages/landing/TermsPage'));
const AdmissionPortal = lazy(() => import('./pages/applicant/AdmissionPortal'));
const AdmissionManagement = lazy(() => import('./pages/school-admin/AdmissionManagement'));
const AdmissionConfiguration = lazy(() => import('./pages/school-admin/AdmissionConfiguration'));

const Gated = ({ featureKey, featureKeys, children }) => (
  <FeatureGate featureKey={featureKey} featureKeys={featureKeys}>{children}</FeatureGate>
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30000,
      gcTime: 5 * 60 * 1000,
    },
  },
});

function AppRoutes() {
  return (
    <Suspense fallback={<ApexLoader label="Loading…" />}>
      <Routes>
      {/* Auth routes */}
      <Route element={<AuthLayout />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/reset-password/new" element={<NewPassword />} />
      </Route>

      <Route element={<OnboardingLayout />}>
        <Route path="/register/welcome" element={<RegistrationWelcome />} />
      </Route>

      <Route path="/maintenance" element={<Maintenance />} />
      <Route path="/apply/*" element={<Suspense fallback={<ApexLoader />}><AdmissionPortal /></Suspense>} />

      {/* Super Admin portal */}
      <Route
        path="/super-admin"
        element={
          <ProtectedRoute roles={['super_admin']}>
            <SuperAdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<SuperAdminDashboard />} />
        <Route path="notifications" element={<NotificationsTodos />} />
        <Route path="notifications/advertise" element={<Advertise />} />
        <Route path="schools" element={<Schools />} />
        <Route path="schools/:schoolId" element={<SchoolDetail />} />
        <Route path="plans/new" element={<PlanEditor />} />
        <Route path="plans/:planId/edit" element={<PlanEditor />} />
        <Route path="plans" element={<PlansAndSubscriptions />} />
        <Route path="billing" element={<BillingOperations />} />
        <Route path="subscriptions" element={<Navigate to="/super-admin/plans" replace />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="audit-logs" element={<AuditLogs />} />
        <Route path="broadcast" element={<Broadcast />} />
        <Route path="settings" element={<SuperAdminSettings />} />
        <Route path="profile" element={<Profile />} />
      </Route>

      {/* School portal (admin, staff, parent — capped at school admin privileges) */}
      <Route
        path="/school-admin"
        element={
          <ProtectedRoute roles={SCHOOL_PORTAL_ROLES} portal={true}>
            <SchoolAdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<SchoolAdminDashboard />} />
        {renderModuleHubRoutes()}
        <Route path="students" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.students}><Students /></Gated>} />
        <Route path="students/new" element={<Gated featureKey="student_management"><StudentWorkspace /></Gated>} />
        <Route path="students/:studentId" element={<Gated featureKey="student_management"><StudentWorkspace /></Gated>} />
        <Route path="admissions/applications" element={<Gated featureKey="admissions"><AdmissionManagement /></Gated>} />
        <Route path="admissions/configuration" element={<ProtectedRoute roles={['school_admin', 'super_admin']}><Gated featureKey="admissions"><AdmissionConfiguration /></Gated></ProtectedRoute>} />
        <Route path="parents" element={<Gated featureKey="parent_management"><Parents /></Gated>} />
        <Route path="parents/new" element={<Gated featureKey="parent_management"><ParentWorkspace /></Gated>} />
        <Route path="parents/:parentId" element={<Gated featureKey="parent_management"><ParentWorkspace /></Gated>} />
        <Route path="academics/terms" element={<Gated featureKey="terms"><Terms /></Gated>} />
        <Route
          path="academics/subject-assignments"
          element={(
            <Gated featureKeys={['subject_assignment', 'teacher_assignments']}>
              <SubjectAssignments />
            </Gated>
          )}
        />
        <Route path="staff" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.staff}><Staff /></Gated>} />
        <Route path="classes" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.classes}><Classes /></Gated>} />
        <Route path="classes/:classId" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.classes}><ClassDetail /></Gated>} />
        <Route path="attendance" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.attendance}><Attendance /></Gated>} />
        <Route path="academics/teacher" element={<Gated featureKey="teacher_workspace"><TeacherWorkspace /></Gated>} />
        <Route path="academics/hod" element={<Gated featureKey="hod_workspace"><HoDWorkspace /></Gated>} />
        <Route path="academics/dos" element={<Gated featureKey="dos_workspace"><DoSWorkspace /></Gated>} />
        <Route path="academics/class-teacher" element={<Gated featureKey="class_teacher_tools"><ClassTeacherWorkspace /></Gated>} />
        <Route path="academics/grading" element={<Gated featureKey="grading"><Grading /></Gated>} />
        <Route
          path="academics/assignments"
          element={(
            <Gated featureKeys={['marks_entry', 'grade_calculation', 'assignments']}>
              <Assignments />
            </Gated>
          )}
        />
        <Route path="academics/assignments/marks" element={<Gated featureKey="marks_entry"><MarksEntry context="assignments" /></Gated>} />
        <Route path="academics/assignments/grades" element={<Gated featureKey="grade_calculation"><GradeCalculation context="assignments" /></Gated>} />
        <Route path="examinations/marks" element={<Gated featureKey="marks_entry"><MarksEntry /></Gated>} />
        <Route path="examinations/grades" element={<Gated featureKey="grade_calculation"><GradeCalculation /></Gated>} />
        <Route path="examinations/results" element={<Gated featureKeys={['result_processing', 'report_cards', 'marks_entry']}><ExaminationResults /></Gated>} />
        <Route path="examinations/approval" element={<Gated featureKey="marks_approval"><MarksApproval /></Gated>} />
        <Route path="examinations/assessments" element={<Gated featureKeys={['assessment_management', 'student_promotion', 'dos_workspace']}><Assessments /></Gated>} />
        <Route path="attendance/lessons" element={<Gated featureKey="lesson_attendance"><LessonAttendance /></Gated>} />
        <Route
          path="attendance/staff"
          element={(
            <Gated featureKey="staff_attendance">
              <StaffAttendance />
            </Gated>
          )}
        />
        <Route
          path="attendance/sessions"
          element={(
            <Gated featureKeys={['attendance_sessions', 'student_attendance', 'lesson_attendance']}>
              <AttendanceSessions />
            </Gated>
          )}
        />
        <Route path="finance" element={<Gated featureKey="student_billing"><FinanceBilling /></Gated>} />
        <Route path="finance/bursar" element={<Gated featureKey="bursar_workspace"><BursarWorkspace /></Gated>} />
        <Route path="finance/assistant" element={<Gated featureKey="assistant_bursar_workspace"><AssistantBursarWorkspace /></Gated>} />
        <Route path="finance/approval" element={<Gated featureKey="transaction_approval"><FinanceApproval /></Gated>} />
        <Route path="finance/payments" element={<Gated featureKey="payment_recording"><Finance /></Gated>} />
        <Route path="finance/analytics" element={<Gated featureKey="finance_analytics"><FinanceAnalytics /></Gated>} />
        <Route path="finance/reports" element={<Gated featureKey="financial_reports"><FinanceReports /></Gated>} />
        <Route path="finance/statements" element={<Gated featureKey="parent_fee_statements"><ParentFeeStatements /></Gated>} />
        <Route path="finance/results-access" element={<Gated featureKeys={['bursar_workspace', 'assistant_bursar_workspace']}><ResultsAccessPolicyPage /></Gated>} />
        <Route path="parent/academics" element={<ParentAcademics />} />
        <Route path="parent/results" element={<ParentAcademics />} />
        <Route path="library" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.library}><Library /></Gated>} />
        <Route path="hostel" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.hostel}><Hostel /></Gated>} />
        <Route path="transport" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.transport}><Transport /></Gated>} />
        <Route path="inventory" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.inventory}><Inventory /></Gated>} />
        <Route path="hr" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.hr}><HR /></Gated>} />
        <Route path="hr/staffs" element={<Gated featureKey="staff_management"><HRStaffs /></Gated>} />
        <Route path="hr/staffs/new" element={<Gated featureKey="staff_management"><StaffWorkspace /></Gated>} />
        <Route path="hr/staffs/:staffId" element={<Gated featureKey="staff_management"><StaffWorkspace /></Gated>} />
        <Route path="payroll" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.payroll}><Payroll /></Gated>} />
        <Route path="reports" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.reports}><Reports /></Gated>} />
        <Route path="communication" element={<Gated featureKey={SCHOOL_ROUTE_FEATURES.communication}><Communication /></Gated>} />
        {/* Settings / permissions / plans are core school-admin surfaces — not plan SKUs */}
        <Route
          path="settings"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <SchoolAdminSettings />
            </ProtectedRoute>
          )}
        />
        <Route
          path="settings/permissions"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <PermissionSettings />
            </ProtectedRoute>
          )}
        />
        <Route
          path="settings/dual-roles"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <DualRolesSettings />
            </ProtectedRoute>
          )}
        />
        <Route
          path="settings/school-boundary"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <SchoolBoundarySettings />
            </ProtectedRoute>
          )}
        />
        <Route
          path="settings/staff-sign-in"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <StaffSignInSettings />
            </ProtectedRoute>
          )}
        />
        <Route
          path="settings/plans"
          element={(
            <ProtectedRoute roles={['school_admin']}>
              <SchoolPlansAndSubscriptions />
            </ProtectedRoute>
          )}
        />
        <Route path="core/user-accounts" element={<Gated featureKey="user_accounts"><UserAccounts /></Gated>} />
        <Route path="core/campuses" element={<Gated featureKey="multi_campus_support"><Campuses /></Gated>} />
        <Route path="academics/timetable/wizard" element={<Gated featureKey="timetables"><TimetableWizard /></Gated>} />
        <Route path="academics/promotion" element={<Navigate to="/school-admin/examinations/assessments" replace />} />
        <Route path="academics/report-cards" element={<Gated featureKeys={['report_cards', 'class_report_cards', 'result_processing']}><AcademicReportCards /></Gated>} />
        <Route path="academics/dos-ops" element={<Gated featureKey="dos_workspace"><DoSOps /></Gated>} />
        <Route path="examinations/report-cards" element={<Navigate to="/school-admin/academics/report-cards" replace />} />
        <Route path="examinations/class-report-cards" element={<Navigate to="/school-admin/academics/report-cards" replace />} />
        {renderChildSubRoutes()}
        <Route path="profile" element={<Profile />} />
        <Route path="notifications" element={<Notifications />} />
        <Route path="upgrade" element={<PlanUpgrade />} />
      </Route>

      {/* Marketing landing — entry point for all visitors */}
      <Route path="/" element={(
        <Suspense fallback={(
          <div className="min-vh-100 d-flex align-items-center justify-content-center">
            <ApexLoader label="Loading…" />
          </div>
        )}
        >
          <HomeEntry />
        </Suspense>
      )}
      />
      <Route path="/terms" element={(
        <Suspense fallback={(
          <div className="min-vh-100 d-flex align-items-center justify-content-center">
            <ApexLoader label="Loading…" />
          </div>
        )}
        >
          <TermsPage />
        </Suspense>
      )}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AppToaster />
        <CookieConsent />
        <BrowserRouter>
          <AuthProvider>
            <MaintenanceProvider>
              <TenantProvider>
                <AppRoutes />
              </TenantProvider>
            </MaintenanceProvider>
          </AuthProvider>
        </BrowserRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

