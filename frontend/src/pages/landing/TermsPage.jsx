import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import Logo from '../../components/Logo';
import './landing.css';
import { privacyPageUrl } from '../../utils/privacyLinks';

const TERMS_SECTIONS = [
  {
    title: '1. About these terms',
    body: 'These draft terms describe access to and use of the Apex Hub school-management and learner-admissions service. They are intended to be read with the applicable school subscription or service agreement, order details, privacy information, and any policies presented in the product. If those documents conflict, the signed agreement for the relevant service should govern to the extent it expressly says so. The legal provider name, registered address, governing law, dispute venue, and effective date have not yet been confirmed; this draft is not effective until reviewed and approved by Apex Hub.',
  },
  {
    title: '2. Who may use the service',
    body: 'Apex Hub is provided to schools and their authorized users, which may include administrators, teachers, staff, learners, parents or guardians, and applicants where the relevant service is enabled. A person accepting terms for a school represents that they are authorized to do so. Individual users must follow their school’s instructions and may use school features only within the access the school grants. Applicants and families may use public admissions features under the notices and instructions shown in that flow.',
  },
  {
    title: '3. Accounts and account security',
    body: 'Users must provide accurate information where requested, keep authentication credentials and one-time codes private, and promptly report suspected account compromise to their school administrator or the Apex Hub contact designated for support. Users must not share accounts or attempt to bypass role, tenant, or school access controls. Schools are responsible for creating, reviewing, and removing user access and for notifying Apex Hub when an authorized account needs administrative action. Apex Hub may use safeguards such as verification, rate limits, session controls, and security logs to protect accounts.',
  },
  {
    title: '4. Service and permitted use',
    body: 'The service provides school administration, academic, learner, admissions, finance, attendance, communication, and related tools as enabled for a school. Available functionality, capacity, and support may depend on the school’s plan and service agreement. Users may use the service for lawful school, education, admissions, and related administrative purposes. They must not: access another school’s or person’s data without authority; probe, disrupt, reverse engineer, or bypass security controls; introduce malicious code; use the service to send unlawful, deceptive, or abusive content; scrape or overload the service; or use data obtained through the service for an unrelated purpose. Nothing in this section authorizes a school to use learner or staff data contrary to law or its notices and agreements.',
  },
  {
    title: '5. School responsibilities and content',
    body: 'The school is responsible for the accuracy and lawful collection of information it enters or asks users to submit; its notices, permissions, and instructions to learners, parents, staff, and applicants; its admission and academic decisions; role assignment; and the retention or export of records as required for its purposes. The school must ensure it has the authority and any required parent or guardian authorization before submitting children’s personal information. Users must provide information they are authorized to provide. Schools should review submissions and documents before relying on them. Apex Hub does not make school admission, grading, employment, or disciplinary decisions.',
  },
  {
    title: '6. School data, privacy, and security',
    body: 'As between Apex Hub and a school, the school retains its rights in the school content and records it submits, subject to the rights of individuals and third parties. The school authorizes Apex Hub to host and process that content as needed to provide, secure, support, and maintain the contracted service and as otherwise documented in the applicable agreement. The parties’ legal roles depend on the purposes and means of each processing activity and applicable law; these draft terms do not by themselves establish those roles or replace a data processing agreement. The privacy pages describe the current working understanding and remain drafts pending confirmation. Users should not place information in the service that they are not authorized to disclose.',
  },
  {
    title: '7. Plans, fees, and payment',
    body: 'The selected plan, subscription period, fees, limits, taxes, payment method, renewal, and cancellation terms should be stated in the school’s order or service agreement. The current codebase includes plan and subscription features, but these draft terms do not establish a complete public price list or universal billing schedule. A school must pay charges due under its applicable agreement. If payment is overdue or a plan ends, access may be limited, suspended, or changed only in accordance with that agreement and applicable law, with reasonable notice where required. Schools should export data before an agreed service end date.',
  },
  {
    title: '8. Ownership and license',
    body: 'Apex Hub and its licensors retain rights in the platform, software, designs, documentation, and marks, excluding school content and other third-party materials. For the subscription period, Apex Hub grants the school a limited, non-exclusive, non-transferable right to let its authorized users access the purchased service for the school’s internal educational and administrative purposes, subject to these terms and the applicable agreement. No ownership of the software or brand transfers to the school. The school grants Apex Hub the limited rights needed to host, transmit, display, back up, and process school content to provide the service.',
  },
  {
    title: '9. Third-party services and integrations',
    body: 'Some service functions may rely on infrastructure, email delivery, authentication, or other third-party providers. Their services may be subject to separate terms and availability. Apex Hub will not ask users to grant unrelated third-party permissions merely to use basic sign-in. The current provider list, processing locations, and applicable contractual safeguards must be confirmed in the approved privacy and service documentation before these terms become effective.',
  },
  {
    title: '10. Availability, maintenance, and support',
    body: 'Apex Hub will use reasonable efforts to operate and maintain the service, but uninterrupted or error-free availability is not promised by this draft. Access may be affected by maintenance, updates, connectivity, events outside reasonable control, or third-party service interruptions. Support channels, service levels, and response commitments are those stated in the school’s applicable agreement or otherwise communicated by Apex Hub. Users should report suspected security incidents promptly through the designated contact route.',
  },
  {
    title: '11. Suspension and termination',
    body: 'A school or user may stop using the service as allowed by the applicable agreement. Apex Hub may restrict or suspend access where reasonably necessary to address a security threat, unlawful use, material breach, non-payment under the applicable agreement, or a school’s suspension from the platform. Where practicable and legally permitted, Apex Hub will notify the school and provide an opportunity to address the issue. Suspension should be limited to the affected accounts or functions when reasonably possible. Data export, deletion, and post-termination handling must follow the school agreement, privacy documentation, and applicable legal obligations.',
  },
  {
    title: '12. Disclaimers and liability',
    body: 'The service is a software tool and does not replace a school’s professional judgment, legal advice, safeguarding duties, financial controls, or required backups and recordkeeping. To the extent permitted by applicable law, the service is provided subject to the warranties and remedies expressly stated in the signed school agreement. Any exclusions or limits of liability, indemnities, and mandatory exceptions must be negotiated and stated in that agreement; this draft does not set a fee cap or exclude liability for matters where limitation is not permitted by law.',
  },
  {
    title: '13. Changes to the service and these terms',
    body: 'Apex Hub may update features and these terms as the service evolves. Changes that materially affect a school’s contracted service should be communicated through the agreed notice channel and handled under the school’s agreement and applicable law. The effective date and version should be displayed with each approved revision. Continued use is not treated as acceptance of a material contractual change unless that method is valid under the applicable agreement and law.',
  },
  {
    title: '14. Governing law and disputes',
    body: 'The governing law, courts or dispute resolution process, and formal notice addresses have not been established from the codebase. They must be selected and reviewed by Apex Hub’s authorized representatives and qualified counsel, then included in the signed school agreement and approved version of these terms. Nothing in this draft removes any non-waivable rights or remedies under applicable law.',
  },
  {
    title: '15. Contact',
    body: 'For school service questions, use the support contact stated in your school agreement. The project contact currently supplied for Apex Hub is client.apexhub@gmail.com; its monitoring and formal assignment for legal notices have not been verified. Do not treat this draft email as a designated privacy officer or formal notice address unless Apex Hub confirms that in an approved document.',
  },
];

export function TermsPage() {
  return (
    <div className="apex-landing lp-legal-page" data-landing-theme="light">
      <header className="lp-legal-header">
        <div className="lp-container lp-legal-header-inner">
          <Link to="/" className="lp-logo-link" aria-label="Back to Apex Hub home">
            <Logo size={40} />
          </Link>
          <Link to="/" className="lp-btn lp-btn-secondary btn-sm">Back to Home</Link>
        </div>
      </header>

      <main className="lp-legal-main">
        <div className="lp-container">
          <motion.div className="lp-legal-card" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}>
            <p className="lp-eyebrow">Legal</p>
            <h1 className="lp-title text-start">Terms and Conditions</h1>
            <p className="lp-subtitle text-start mb-4">
              Draft for review · Prepared December 17, 2026. These terms are not effective until approved and issued by Apex Hub.
            </p>

            <div className="lp-terms-notice" role="note"><strong>Working draft</strong><span>The provider’s legal identity, governing law, final commercial terms, service levels, and contractual privacy arrangements still require confirmation and legal review. This page is not a signed school agreement or an operative legal notice.</span></div>

            <div className="lp-legal-body">
              {TERMS_SECTIONS.map((section) => (
                <motion.section key={section.title} className="lp-legal-section" initial={{ opacity: 0, y: 12 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.16 }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}>
                  <h2>{section.title}</h2>
                  <p>{section.body}</p>
                </motion.section>
              ))}
            </div>
          </motion.div>
        </div>
      </main>

      <footer className="lp-legal-footer">
        <div className="lp-container lp-footer-bottom">
          <span>&copy; 2026 Apex Hub. All rights reserved.</span>
          <nav className="lp-footer-bottom-links" aria-label="Footer legal and social">
            <a href={privacyPageUrl()}>Privacy</a>
            <Link to="/terms">Terms</Link>
            <a href="https://twitter.com" target="_blank" rel="noopener noreferrer">Twitter</a>
            <a href="https://linkedin.com" target="_blank" rel="noopener noreferrer">LinkedIn</a>
          </nav>
        </div>
      </footer>
    </div>
  );
}

export default TermsPage;
