import assert from 'node:assert/strict';
import test from 'node:test';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const AuditShare = require('../public/audit_share.js');

test('isValidPath accepts rooted paths, rejects junk', () => {
  assert.equal(AuditShare.isValidPath('/blog/autonomous-agents'), true);
  assert.equal(AuditShare.isValidPath('/'), true);
  assert.equal(AuditShare.isValidPath('blog/no-slash'), false);
  assert.equal(AuditShare.isValidPath('/has space'), false);
  assert.equal(AuditShare.isValidPath('/tab\there'), false);
  assert.equal(AuditShare.isValidPath(''), false);
  assert.equal(AuditShare.isValidPath(null), false);
  assert.equal(AuditShare.isValidPath('/' + 'a'.repeat(200)), false);
});

test('parseAuditLink reads preset+path, drops invalid', () => {
  assert.deepEqual(
    AuditShare.parseAuditLink('?preset=strict&path=%2Fadmin%2Fsecret'),
    { preset: 'strict', path: '/admin/secret' }
  );
  assert.equal(AuditShare.parseAuditLink('?preset=evil&path=noroot'), null);
  assert.deepEqual(AuditShare.parseAuditLink('?preset=saas'), { preset: 'saas' });
  assert.deepEqual(AuditShare.parseAuditLink('?path=%2Fapi%2Fprivate'), { path: '/api/private' });
  assert.equal(AuditShare.parseAuditLink(''), null);
});

test('buildAuditLink round-trips through parseAuditLink', () => {
  const o = { preset: 'balanced', path: '/checkout/secret' };
  assert.deepEqual(AuditShare.parseAuditLink(AuditShare.buildAuditLink(o)), o);
});

test('buildAuditLink drops invalid values silently', () => {
  const q = AuditShare.buildAuditLink({ preset: 'nope', path: 'relative' });
  assert.equal(q, '');
  assert.ok(AuditShare.buildAuditLink({ preset: 'ai-welcome' }).includes('preset=ai-welcome'));
});

test('PRESET_KEYS matches the four studio presets', () => {
  assert.deepEqual(AuditShare.PRESET_KEYS, ['ai-welcome', 'balanced', 'saas', 'strict']);
});
