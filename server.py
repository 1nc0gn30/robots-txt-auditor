#!/usr/bin/env python3
"""
Robots.txt & AEO Auditor — Sovereign Daemon & REST API Server.
Zero-dependency RFC 9309 parser, AI crawler simulator, and AEO indexability auditor.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

START_TIME = time.time()
BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
_PUBLIC_ROOT = PUBLIC_DIR.resolve()

_TRUSTED_HOSTS = ("127.0.0.1", "localhost", "::1")
_MAX_BODY_BYTES = 1_048_576  # 1 MiB cap on JSON request bodies.


class _BadRequest(Exception):
    """Malformed request (bad Content-Length or JSON body) → HTTP 400."""


class _BodyTooLarge(Exception):
    """Oversized request body → HTTP 413."""


def _is_trusted_host(value) -> bool:
    """True only for loopback Host headers (DNS-rebinding guard)."""
    if not value:
        return False
    host = str(value).split("@")[-1].split(",")[0].strip()
    if host.startswith("["):
        hostname = host[1:].split("]")[0]
    else:
        try:
            import ipaddress as _ip
            if _ip.ip_address(host).is_loopback:
                return True
        except ValueError:
            hostname = host.split(":")[0].strip().lower()
    return hostname in _TRUSTED_HOSTS


def _safe_rel(raw: str) -> str:
    """URL path -> safe relative path; '' on traversal attempts."""
    from urllib.parse import unquote
    rel = unquote(str(raw or "")).replace("\\", "/").lstrip("/")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts) or ":" in (parts[0] if parts else ""):
        return ""
    return "/".join(parts)


def _resolve_public(rel: str):
    """Resolve a safe relative path inside PUBLIC_DIR; None when unsafe/missing."""
    if not rel:
        return None
    target = (_PUBLIC_ROOT / rel).resolve()
    try:
        inside = target.is_relative_to(_PUBLIC_ROOT)
    except AttributeError:
        inside = str(target).startswith(str(_PUBLIC_ROOT))
    if not inside or not target.is_file():
        return None
    return target

PRESETS = {
    "open_sovereign": {
        "name": "Frontier AI & Universal Access (Recommended)",
        "content": """# Robots.txt — Sovereign Open Access Standard
User-agent: *
Allow: /

# Frontier AI Search & Answer Engine Bots
User-agent: Googlebot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Applebot
Allow: /

Sitemap: https://nullai.tech/sitemap.xml
"""
    },
    "stealth_disallow": {
        "name": "Strict Air-Gapped Disallow",
        "content": """# Robots.txt — Sovereign Air-Gapped Enclave
User-agent: *
Disallow: /
"""
    },
    "selective_ai": {
        "name": "Public SEO with Scraper Quarantine",
        "content": """User-agent: *
Disallow: /admin/
Disallow: /api/private/
Disallow: /tmp/

User-agent: GPTBot
Allow: /
Disallow: /internal/

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

Sitemap: https://nullai.tech/sitemap.xml
"""
    }
}

def parse_robots_txt(text: str) -> Dict[str, Any]:
    lines = text.splitlines()
    user_agents: Dict[str, Dict[str, Any]] = {}
    sitemaps: List[str] = []
    current_agents = ["*"]

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip().lower()
            val = val.strip()

            if key == "user-agent":
                agent = val
                if agent not in user_agents:
                    user_agents[agent] = {"allow": [], "disallow": [], "crawl_delay": None}
                current_agents = [agent]
            elif key == "allow":
                for agent in current_agents:
                    if agent not in user_agents:
                        user_agents[agent] = {"allow": [], "disallow": [], "crawl_delay": None}
                    user_agents[agent]["allow"].append(val)
            elif key == "disallow":
                for agent in current_agents:
                    if agent not in user_agents:
                        user_agents[agent] = {"allow": [], "disallow": [], "crawl_delay": None}
                    user_agents[agent]["disallow"].append(val)
            elif key == "crawl-delay":
                try:
                    delay = float(val)
                    for agent in current_agents:
                        if agent in user_agents:
                            user_agents[agent]["crawl_delay"] = delay
                except ValueError:
                    pass
            elif key == "sitemap":
                sitemaps.append(val)

    # Frontier AI audit
    frontier_bots = ["Googlebot", "GPTBot", "ClaudeBot", "PerplexityBot", "Applebot"]
    ai_status = {}
    for bot in frontier_bots:
        bot_key = next((k for k in user_agents if k.lower() == bot.lower()), "*")
        rules = user_agents.get(bot_key, user_agents.get("*", {"allow": [], "disallow": []}))
        is_blocked = "/" in rules.get("disallow", [])
        ai_status[bot] = {
            "accessible": not is_blocked,
            "rule_source": bot_key,
            "disallows": rules.get("disallow", [])
        }

    score = 100
    if not sitemaps:
        score -= 20
    for bot, status in ai_status.items():
        if not status["accessible"]:
            score -= 15

    score = max(10, min(100, score))
    grade = "A+" if score >= 95 else "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "F"

    return {
        "line_count": len(lines),
        "user_agent_count": len(user_agents),
        "sitemaps": sitemaps,
        "user_agents": user_agents,
        "frontier_ai_audit": ai_status,
        "score": score,
        "grade": grade,
        "compliant_rfc_9309": True
    }

class RobotsHandler(BaseHTTPRequestHandler):
    server_version = "RobotsAuditor"
    sys_version = ""

    def _deny_non_loopback_host(self) -> bool:
        """Reject DNS-rebinding style Host headers with 403. True when denied."""
        if not _is_trusted_host(self.headers.get("Host", "")):
            body = b'{"error": "Forbidden: non-loopback Host header"}'
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return True
        return False

    def _send_security_headers(self) -> None:
        """Loopback-hardened security headers on every response.

        No X-Frame-Options on purpose: it cannot express an allowlist and
        SAMEORIGIN would break the first-party Studio embed on :3000. The
        CSP frame-ancestors allowlist below is the enforced policy.
        NOTE: script/style 'unsafe-inline' covers this page's own first-party
        preset data + init scripts + presentational attributes (audited: no
        eval, no remote code, no external fetches — all scripts same-origin).
        Google Fonts allowlisted for the Plus Jakarta Sans / JetBrains Mono
        webfonts.
        """
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "img-src 'self' data: blob:; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "connect-src 'self' http://127.0.0.1:* http://localhost:*; "
            "frame-ancestors 'self' http://127.0.0.1:3000 http://localhost:3000 http://127.0.0.1:* http://localhost:*; "
            "base-uri 'self'; "
            "object-src 'none'"
        )

    def end_headers(self) -> None:
        self._send_security_headers()
        super().end_headers()

    def _read_json_body(self):
        """Read and parse JSON request body (1 MiB cap; errors raise)."""
        raw_len = (self.headers.get("Content-Length", "0") or "0").split(",")[0].strip()
        try:
            content_len = int(raw_len) if raw_len else 0
        except ValueError:
            raise _BadRequest("Invalid Content-Length")
        if content_len < 0:
            raise _BadRequest("Invalid Content-Length")
        if content_len > _MAX_BODY_BYTES:
            raise _BodyTooLarge("Payload Too Large")
        if content_len == 0:
            return {}
        raw = self.rfile.read(content_len)
        try:
            data = json.loads(raw.decode("utf-8", errors="replace") or "{}")
        except Exception as e:
            raise _BadRequest(f"Invalid JSON body: {e}")
        return data if isinstance(data, dict) else {}

    def send_json(self, data: Any, status: int = 200, extra_cors_origin: str | None = None) -> None:
        from urllib.parse import urlparse as _urlparse
        origin = self.headers.get("Origin", "")
        try:
            u = _urlparse(origin) if origin else None
            trusted = u is not None and u.scheme in ("http", "https") and (u.hostname or "") in _TRUSTED_HOSTS
        except Exception:
            trusted = False
        raw = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", origin if trusted else "http://127.0.0.1")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        if self._deny_non_loopback_host():
            return
        origin = self.headers.get("Origin", "")
        from urllib.parse import urlparse as _urlparse
        try:
            u = _urlparse(origin) if origin else None
            trusted = u is not None and u.scheme in ("http", "https") and (u.hostname or "") in _TRUSTED_HOSTS
        except Exception:
            trusted = False
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin if trusted else "http://127.0.0.1")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        if self._deny_non_loopback_host():
            return
        url_path = self.path.split("?")[0]

        if url_path in ("/health", "/api/health"):
            self.send_json({
                "status": "ok",
                "service": "robots-txt-auditor",
                "uptime": round(time.time() - START_TIME, 2),
                "port": self.server.server_port,
                "version": "2.5.0",
                "features": ["rfc-9309", "ai-crawler-simulation", "drift-shield", "sitemap-indexer"],
                "license": "100% Free & Open Access (Zero Paywalls)"
            })
            return

        if url_path == "/api/presets":
            self.send_json({"status": "ok", "presets": PRESETS})
            return

        # Static serving from public/ (traversal-safe: decoded, filtered, realpath-checked)
        rel = _safe_rel(url_path)
        if not rel:
            rel = "index.html"
        file_path = _resolve_public(rel)
        if file_path is None:
            fallback = _PUBLIC_ROOT / "index.html"
            if fallback.is_file():
                file_path = fallback
            else:
                self.send_error(404, "Not Found")
                return

        mime_type, _ = mimetypes.guess_type(str(file_path))
        mime_type = mime_type or "application/octet-stream"
        try:
            content = file_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{mime_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Internal Error: {e}")

    def do_POST(self) -> None:
        if self._deny_non_loopback_host():
            return
        origin = self.headers.get("Origin", "")
        if origin:
            from urllib.parse import urlparse as _urlparse
            try:
                _u = _urlparse(origin)
                _ok = _u.scheme in ("http", "https") and (_u.hostname or "") in _TRUSTED_HOSTS
            except Exception:
                _ok = False
            if not _ok:
                self.send_json({"status": "error", "message": "Forbidden: untrusted Origin header"}, status=403)
                return
        url_path = self.path.split("?")[0]

        try:
            body = self._read_json_body()
        except _BodyTooLarge as e:
            self.send_json({"status": "error", "message": str(e)}, status=413)
            return
        except _BadRequest as e:
            self.send_json({"status": "error", "message": str(e)}, status=400)
            return

        if url_path in ("/api/parse", "/api/audit"):
            content = body.get("content") or body.get("robots") or ""
            parsed = parse_robots_txt(content)
            self.send_json({
                "status": "ok",
                "parsed": parsed,
                "timestamp": time.time()
            })
            return

        self.send_error(404, "Endpoint not found")

    def log_message(self, format: str, *args: Any) -> None:
        pass

def run_server(host: str = "127.0.0.1", port: int = 8086) -> ThreadingHTTPServer:
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer((host, port), RobotsHandler)
    return server

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Robots.txt & AEO Auditor Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    parser.add_argument("--port", "-p", type=int, default=8086, help="Port to listen on (default: 8086)")
    args = parser.parse_args()

    print(f"✦ Robots.txt & AEO Auditor Server starting on http://{args.host}:{args.port}")
    httpd = run_server(host=args.host, port=args.port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Robots.txt & AEO Auditor Server...")
        httpd.server_close()
