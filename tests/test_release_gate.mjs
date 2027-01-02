import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  evaluateReleaseChanges,
  isStrategicPath,
  isContentPagePath,
  findForbiddenTrackedPaths,
} from '../scripts/release-gate.mjs';

test('non-HTML docs/scripts/brand image updates pass freely under Option B stabilization', () => {
  const res = evaluateReleaseChanges({
    changedFiles: [
      'AGENTS.md',
      'docs/AUTONOMOUS-COMMERCIAL-OPS.md',
      'scripts/release-gate.mjs',
      'assets/brand/favicon.svg',
      'assets/brand/og-brand.png',
    ],
    rolling24hFiles: [],
    nowMs: Date.parse('2027-01-03T10:00:00Z'),
  });
  assert.equal(res.allowed, true);
  assert.equal(res.changedPagesCount, 0);
});

test('bounded <=4 HTML page batch passes under Option B stabilization', () => {
  const res = evaluateReleaseChanges({
    changedFiles: ['kreatin.html', 'super-10.html', 'personlig-vard.html', 'sulfatfritt-schampo.html'],
    rolling24hFiles: [],
    nowMs: Date.parse('2027-01-03T10:00:00Z'),
  });
  assert.equal(res.allowed, true);
  assert.equal(res.changedPagesCount, 4);
});

test('>=5 HTML pages blocked during Option B stabilization without Owner approval', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-gate-'));
  try {
    const res = evaluateReleaseChanges({
      changedFiles: ['a.html', 'b.html', 'c.html', 'd.html', 'e.html'],
      rolling24hFiles: [],
      approvalDir: tmpDir,
      nowMs: Date.parse('2027-01-03T10:00:00Z'),
    });
    assert.equal(res.allowed, false);
    assert.ok(res.reasons.some((r) => r.includes('OPTION_B_STABILIZATION_CAP')));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('strategic paths blocked without Owner approval', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-gate-'));
  try {
    assert.equal(isStrategicPath('_worker.js'), true);
    assert.equal(isStrategicPath('assets/fragments/header-sv.html'), true);
    assert.equal(isStrategicPath('assets/css/levnytt.css'), true);
    assert.equal(isContentPagePath('finns-det-billigare-alternativ.html'), true);
    assert.equal(isContentPagePath('404.html'), false);

    const res = evaluateReleaseChanges({
      changedFiles: ['_worker.js'],
      approvalDir: tmpDir,
      nowMs: Date.parse('2027-01-03T10:00:00Z'),
    });
    assert.equal(res.allowed, false);
    assert.ok(res.reasons.some((r) => r.includes('SITEWIDE_STRATEGIC_FILES')));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('forbidden internal operational paths hard-blocked even with approval', () => {
  const hits = findForbiddenTrackedPaths(['ops/work-queue.json', 'secrets/token.json', '.env']);
  assert.equal(hits.length, 3);
  const res = evaluateReleaseChanges({
    changedFiles: ['ops/work-queue.json'],
    nowMs: Date.parse('2027-01-03T10:00:00Z'),
  });
  assert.equal(res.allowed, false);
  assert.equal(res.hardBlock, true);
});

test('read-only exact-commit Owner approval unlocks authorized targeted batch', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-gate-'));
  try {
    const file = path.join(tmpDir, 'levnytt-site.approval.json');
    const headSha = '1234567890abcdef1234567890abcdef12345678';
    fs.writeFileSync(file, JSON.stringify({
      approvedBy: 'Owner',
      repo: 'levnytt-site',
      targetHead: headSha,
      impactAssessment: 'Owner 2027-01-02 approved 14 title bug fixes only; zero URL or layout changes.',
      rollbackCommit: '83caf5fb387cff59adc147ff71018ad4af123500',
      expiresAt: '2027-01-04T12:00:00Z',
    }));
    fs.chmodSync(file, 0o444);

    const res = evaluateReleaseChanges({
      changedFiles: ['a.html', 'b.html', 'c.html', 'd.html', 'e.html', 'f.html'],
      headSha,
      approvalDir: tmpDir,
      nowMs: Date.parse('2027-01-03T18:00:00Z'),
    });
    assert.equal(res.allowed, true);
    assert.equal(res.approvedByOwner, true);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
