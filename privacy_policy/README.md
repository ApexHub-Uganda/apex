# Apex Hub Privacy Documentation

This is a self-contained static documentation site. It uses local HTML, CSS, and a small progressive-enhancement script for scroll reveals and the return-to-app link; it needs no backend and is intended to publish from the repository's `privacy_policy/` directory through GitHub Pages.

The Apex Hub SVG is included in this directory so its branding remains available when the site is published independently of the React application. The application copy is maintained under `frontend/public/assets/branding/` for Vite's static-asset pipeline.

## Status before publishing

All documents in this site are **drafts for legal and business review**. The public-facing pages show a draft warning. They are not effective contractual notices and must not be treated as approved until Apex Hub's legal entity, privacy contact, actual providers/locations, retention practices, legal bases and school responsibilities have been confirmed and the documents approved by authorized management and qualified Ugandan counsel.

The site describes system behavior only where supported by source review. Internal remediation items are in [`../docs/PRIVACY_COMPLIANCE_GAP_REPORT.md`](../docs/PRIVACY_COMPLIANCE_GAP_REPORT.md); that report is not part of the public site.

## Preview locally

With the frontend's Vite development server running, open `/privacy_policy/` on the same origin. Vite serves the draft site directly, without a fixed port. For a standalone preview, run this from the repository root:

```powershell
python -m http.server 0 --directory privacy_policy
```

The server prints the local origin/port it selects. Set `VITE_PRIVACY_POLICY_BASE_URL` in the frontend's local environment to that origin followed by `/` so application policy links point to the standalone preview. The default Vite development integration already uses `/privacy_policy/`.

## GitHub Pages

The repository is `ApexHub-Uganda/apex`; if GitHub Pages is enabled for that repository with its default project site, the expected base is:

`https://apexhub-uganda.github.io/apex/`

The workflow publishes the contents of `privacy_policy/` at the repository Pages root, so this is a repository-derived candidate URL, **not evidence that Pages is enabled or that the URL is live**. Confirm the repository's Pages setting and test the published URL before configuring it in a production frontend build. If a custom domain is approved later, set `VITE_PRIVACY_POLICY_BASE_URL` to the custom-domain path; application components use a single URL helper.

An isolated workflow is provided at `.github/workflows/privacy-pages.yml`. It is manual-only (`workflow_dispatch`) and will not publish on a normal code push. To publish after approval:

1. Have the public documents approved and remove the draft banner by an explicit reviewed change.
2. In GitHub repository settings, enable Pages with **GitHub Actions** as the source; grant the repository workflow permission to deploy Pages.
3. Run **Privacy documentation site → Run workflow** from the Actions tab on the intended branch.
4. Confirm the workflow result and inspect each policy's direct URL, links, mobile layout, HTTPS and metadata.
5. Configure the frontend environment variable to the confirmed public base URL, then build/deploy the frontend through its existing release process.

The workflow does not change repository settings and does not run on a push. A later policy update should repeat the review and manual publication process.

## Updating documents

- Keep the public drafts in plain HTML and preserve relative links so GitHub Pages project paths work.
- Update version, approval/effective date, change summary and review owner after management/legal approval. Do not put internal risk notes or production secrets in public pages.
- Keep legal research in [`documents/regulatory-references.md`](documents/regulatory-references.md) and the fuller internal analysis in `../docs/PRIVACY_REGULATORY_RESEARCH.md`.
- Update the internal inventory and gap report whenever data fields, providers, storage regions, legal entity, retention or workflows change.
- Run the privacy-site link and accessibility checks described in the repository's engineering review before each publication.
