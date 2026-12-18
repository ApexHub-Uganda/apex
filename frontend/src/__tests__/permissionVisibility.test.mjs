import test from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import fs from 'node:fs/promises';
import { build } from 'esbuild';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const srcRoot = path.resolve(__dirname, '..');
const frontendRoot = path.resolve(srcRoot, '..');

async function loadComponent(relativePath, exportName = 'default') {
  const outfile = path.join(
    frontendRoot,
    `.tmp-test-${path.basename(relativePath, path.extname(relativePath))}-${Date.now()}-${Math.random().toString(36).slice(2)}.mjs`,
  );
  await build({
    entryPoints: [path.join(srcRoot, relativePath)],
    outfile,
    bundle: true,
    platform: 'node',
    format: 'esm',
    jsx: 'automatic',
    packages: 'external',
    define: {
      'import.meta.env': JSON.stringify({
        VITE_API_BASE_URL: '/api/v1',
        VITE_PRIVACY_POLICY_BASE_URL: '',
      }),
    },
  });
  try {
    const mod = await import(pathToFileURL(outfile).href);
    return mod[exportName];
  } finally {
    await fs.unlink(outfile).catch(() => {});
  }
}

function renderWithQueryClient(element) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return renderToStaticMarkup(
    React.createElement(QueryClientProvider, { client }, element),
  );
}

test('UserDeleteDangerZone hides destructive controls unless user has read and write access', async () => {
  const UserDeleteDangerZone = await loadComponent('components/UserDeleteDangerZone.jsx');

  const noAccessHtml = renderToStaticMarkup(
    React.createElement(UserDeleteDangerZone, {
      entityLabel: 'student',
      recordName: 'Jane Doe',
      onDelete: async () => {},
      canRead: false,
      canWrite: false,
    }),
  );
  assert.equal(noAccessHtml, '');

  const readOnlyHtml = renderToStaticMarkup(
    React.createElement(UserDeleteDangerZone, {
      entityLabel: 'student',
      recordName: 'Jane Doe',
      onDelete: async () => {},
      canRead: true,
      canWrite: false,
    }),
  );
  assert.equal(readOnlyHtml, '');

  const writeHtml = renderToStaticMarkup(
    React.createElement(UserDeleteDangerZone, {
      entityLabel: 'student',
      recordName: 'Jane Doe',
      onDelete: async () => {},
      canRead: true,
      canWrite: true,
    }),
  );
  assert.match(writeHtml, /Danger Zone/);
  assert.match(writeHtml, /Delete student/);
});

test('ParentForm disables fields and hides submit button when readOnly is true', async () => {
  const ParentForm = await loadComponent('components/ParentForm.jsx');

  const readOnlyHtml = renderToStaticMarkup(
    React.createElement(ParentForm, {
      mode: 'edit',
      readOnly: true,
      submitLabel: 'Save parent profile',
      onSubmit: async () => {},
    }),
  );
  assert.match(readOnlyHtml, /<fieldset[^>]*disabled/);
  assert.doesNotMatch(readOnlyHtml, /Save parent profile/);

  const writableHtml = renderToStaticMarkup(
    React.createElement(ParentForm, {
      mode: 'edit',
      readOnly: false,
      submitLabel: 'Save parent profile',
      onSubmit: async () => {},
    }),
  );
  assert.doesNotMatch(writableHtml, /<fieldset[^>]*disabled/);
  assert.match(writableHtml, /Save parent profile/);
});

test('StudentForm disables fields and hides submit button when readOnly is true', async () => {
  const StudentForm = await loadComponent('components/StudentForm.jsx');

  const readOnlyHtml = renderWithQueryClient(
    React.createElement(StudentForm, {
      mode: 'edit',
      readOnly: true,
      submitLabel: 'Save student profile',
      onSubmit: async () => {},
    }),
  );
  assert.match(readOnlyHtml, /<fieldset[^>]*disabled/);
  assert.doesNotMatch(readOnlyHtml, /Save student profile/);

  const writableHtml = renderWithQueryClient(
    React.createElement(StudentForm, {
      mode: 'edit',
      readOnly: false,
      submitLabel: 'Save student profile',
      onSubmit: async () => {},
    }),
  );
  assert.doesNotMatch(writableHtml, /<fieldset[^>]*disabled/);
  assert.match(writableHtml, /Save student profile/);
});

test('Directory and hostel feature keys map to parent module keys', async () => {
  const getModuleKeyForFeature = await loadComponent('config/schoolModules.js', 'getModuleKeyForFeature');

  assert.equal(getModuleKeyForFeature('hostel_management'), 'hostel');
  assert.equal(getModuleKeyForFeature('student_management'), 'core_management');
  assert.equal(getModuleKeyForFeature('parent_management'), 'core_management');
  assert.equal(getModuleKeyForFeature('staff_management'), 'human_resource');
});

test('SCHOOL_MODULES has no duplicate child paths or feature_keys across modules', async () => {
  const SCHOOL_MODULES = await loadComponent('config/schoolModules.js', 'SCHOOL_MODULES');

  const seenFeatureKeys = new Set();
  const seenChildPaths = new Set();
  for (const mod of SCHOOL_MODULES) {
    for (const key of mod.feature_keys || []) {
      assert.equal(seenFeatureKeys.has(key), false, `Duplicate feature_key '${key}'`);
      seenFeatureKeys.add(key);
    }
    for (const child of mod.children || []) {
      if (child.path && child.feature_key !== 'dos_workspace' && child.feature_key !== 'class_report_cards' && child.feature_key !== 'admissions') {
        assert.equal(seenChildPaths.has(child.path), false, `Duplicate child path '${child.path}'`);
        seenChildPaths.add(child.path);
      }
    }
  }
});
