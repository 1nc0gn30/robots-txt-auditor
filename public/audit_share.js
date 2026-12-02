/**
 * Robots.txt Auditor shareable audit links (pure, no DOM).
 *
 * Encodes the preset + test path into a shareable query string
 * (?preset=&path=) and parses it back with strict allowlists.
 * Prefill only — pure client-side render, never touches the network.
 *
 * UMD: works as window.AuditShare in the browser and as a CommonJS module
 * under node for unit tests.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.AuditShare = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var PRESET_KEYS = ['ai-welcome', 'balanced', 'saas', 'strict'];

  function isValidPath(s) {
    if (typeof s !== 'string') return false;
    if (s.length < 1 || s.length > 200) return false;
    if (s.charAt(0) !== '/') return false;
    // eslint-disable-next-line no-control-regex
    if (/[\s\x00-\x1f\x7f]/.test(s)) return false;
    return true;
  }

  function parseAuditLink(search) {
    var p;
    try {
      p = new URLSearchParams(search || '');
    } catch (e) {
      return null;
    }
    var out = {};
    if (p.has('preset')) {
      var k = p.get('preset');
      if (PRESET_KEYS.indexOf(k) >= 0) out.preset = k;
    }
    if (p.has('path')) {
      var t = p.get('path');
      if (isValidPath(t)) out.path = t;
    }
    return Object.keys(out).length ? out : null;
  }

  function buildAuditLink(o) {
    var p = new URLSearchParams();
    o = o || {};
    if (PRESET_KEYS.indexOf(o.preset) >= 0) p.set('preset', o.preset);
    if (isValidPath(o.path)) p.set('path', o.path);
    return p.toString() ? '?' + p.toString() : '';
  }

  return {
    PRESET_KEYS: PRESET_KEYS,
    isValidPath: isValidPath,
    parseAuditLink: parseAuditLink,
    buildAuditLink: buildAuditLink
  };
}));
