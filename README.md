<h1 align="center">Robots.txt &amp; AEO Auditor</h1>

<p align="center">Zero-dependency RFC 9309 robots.txt parser, AI crawler simulator, and local HTTP workstation.</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.5.0-blue?style=flat-square" alt="version 2.5.0" />
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="license MIT" />
  <img src="https://img.shields.io/badge/RFC-9309-lightgrey?style=flat-square" alt="RFC 9309" />
  <img src="https://img.shields.io/badge/port-8086-orange?style=flat-square" alt="port 8086" />
</p>

![Robots.txt Auditor Hero Banner](assets/hero-banner.svg)

| Score range | Grade scale | Bots in matrix | Built-in presets |
| :---: | :---: | :---: | :---: |
| 10–100 | A+ / A / B / C / F | 5 | 3 |

- **Zoth Studio v2 Dossier**: [https://zoth.nullai.tech/tools/robots-txt-auditor](https://zoth.nullai.tech/tools/robots-txt-auditor)
- **Repository**: [https://github.com/1nc0gn30/robots-txt-auditor](https://github.com/1nc0gn30/robots-txt-auditor)
- **Default Loopback Endpoint**: `http://127.0.0.1:8086`

## 30-Second Quickstart

```bash
git clone https://github.com/1nc0gn30/robots-txt-auditor.git
cd robots-txt-auditor

# Start the HTTP workstation and REST API on 127.0.0.1:8086
python3 server.py --host 127.0.0.1 --port 8086
```

Open `http://127.0.0.1:8086` in your browser, or run via npm scripts:

```bash
npm run serve
```

Then audit a preset with no daemon required:

```bash
./bin/robots-txt-auditor --preset open_sovereign
```

## What It Does

Modern web properties govern both search engine crawlers and AI answer engines (`GPTBot`, `OAI-SearchBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`, `Bytespider`). `robots-txt-auditor` parses `robots.txt` files against RFC 9309 rules and evaluates crawler access deterministically:

- **RFC 9309 Directive Parser (`parse_robots_txt`)**: Groups `User-agent` blocks, evaluates `Allow`, `Disallow`, `Crawl-delay`, and `Sitemap` declarations, and detects root lockouts (`Disallow: /`), missing sitemap declarations, and excessive crawl delays.
- **AI Crawler Matrix**: Computes effective access (`ALLOWED` vs. `BLOCKED`), inherited wildcard (`*`) fallback vs. explicit bot overrides, and active `Disallow` patterns across major search and AI bots (`Googlebot`, `GPTBot`, `ClaudeBot`, `PerplexityBot`, `Applebot`).
- **Curated Policy Presets (`PRESETS`)**: Built-in `open_sovereign` (full search + AI answer engine access), `selective_ai` (allow search/citation bots while blocking training scrapers), and `stealth_disallow` templates.
- **Dual Execution Modes**: Runs 100% client-side in `public/index.html` or via the local REST API and CLI (`server.py` / `bin/robots-txt-auditor`).

## Architecture

```mermaid
flowchart TD
    A["robots.txt input<br/>(file / raw text / named preset)"] --> B["RFC 9309 parser<br/>(server.py :: parse_robots_txt)"]
    B --> C["User-agent group resolver<br/>(explicit bot rule vs '*' fallback)"]
    B --> D["AI crawler matrix<br/>(GPTBot, ClaudeBot, PerplexityBot, Googlebot, Applebot)"]
    B --> E["Hygiene scorer<br/>(0-100 score, A+ to F grade)"]
    C --> F["HTTP workstation<br/>(127.0.0.1:8086)"]
    D --> F
    E --> F
    C --> G["CLI<br/>(bin/robots-txt-auditor)"]
    D --> G
    E --> G
```

## CLI & API

`bin/robots-txt-auditor` audits files, raw strings, or named presets directly (using the running `:8086` daemon when online or falling back to `parse_robots_txt` in-process):

```bash
# Check daemon health and JSON telemetry
./bin/robots-txt-auditor --status
./bin/robots-txt-auditor --json

# List curated RFC 9309 & AI crawler policy presets
./bin/robots-txt-auditor --presets

# Audit a named preset or local robots.txt file
./bin/robots-txt-auditor --preset open_sovereign
./bin/robots-txt-auditor --audit public/robots.txt --json

# Start the local daemon on 127.0.0.1:8086 if not already running
./bin/robots-txt-auditor --serve
```

| CLI flag | Effect |
| :--- | :--- |
| `--status` | Report install state and daemon health on `http://127.0.0.1:8086` |
| `--presets` | List `open_sovereign`, `selective_ai`, `stealth_disallow` |
| `--preset NAME` | Audit a named preset (add `--json` for raw output) |
| `--audit PATH` | Audit a file path, preset name, or raw `robots.txt` string |
| `--serve` | Start the local daemon on port `8086` |
| `--ui` | Print the local workbench URL |
| `--json` | Emit JSON telemetry instead of the text report |

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Web auditor workstation (`public/index.html`) |
| `GET` | `/health`, `/api/health` | Service health, version, uptime, and feature list |
| `GET` | `/api/presets` | Retrieve curated `robots.txt` policy templates |
| `POST` | `/api/parse`, `/api/audit` | Parse and score `{"content": "User-agent: *\nAllow: /\n..."}` |

Example `curl` audit:

```bash
curl -s -X POST http://127.0.0.1:8086/api/audit \
  -H "Content-Type: application/json" \
  -d '{"content": "User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml"}'
```

## Testing & Verification

```bash
python3 -m pytest -q
./bin/robots-txt-auditor --help
./bin/robots-txt-auditor --preset selective_ai --json
```

Additional harnesses from `package.json`: `npm run test:ui` (`python3 scripts/verify_ui.py`) and `npm run test:guardrail` (`node test_guardrail.mjs`).

<details>
<summary>Repository tree</summary>

```text
robots-txt-auditor/
├── assets/hero-banner.svg
├── banner.png
├── bin/robots-txt-auditor
├── bin/robots-txt-auditor-tui
├── electron/main.cjs
├── favicon.ico / icon.png
├── netlify.toml
├── package.json
├── public/
│   ├── index.html
│   ├── robots.txt / sitemap.xml / ai.txt / llms.txt
│   ├── audit_share.js / sovereign_tutorial.js
│   ├── wave.css / wave-states.css
│   └── api/netlify-ax.json / api/netlify-ax-mcp.json
├── scripts/verify_ui.py
├── server.py
├── test_guardrail.mjs
└── tests/
    ├── test_robots_txt_auditor.py
    ├── test_loopback_guards.py
    └── test_audit_share.mjs
```

</details>

## Support & License

100% free and open-source software under the MIT License with zero paywalls.

- Optional support: [Buy Us a Coffee via Stripe](https://buy.stripe.com/3cIfZg27PdKo2D64Ocfw40X)
- **Solana Tip Address**: `GG2eQbVh8ut1BK6j1A2tz7pSySdLpD38BgyEhGcxdXoK`
- Engineered by **Neal Frazier Tech (`@1nc0gn30`) • NullAI Platform** ([https://nullai.tech](https://nullai.tech)) • [GitHub Repository](https://github.com/1nc0gn30/robots-txt-auditor)
