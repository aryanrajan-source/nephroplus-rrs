# NephroPlus — AI Voice-Based Resolution Request (RRS) System
### Solution Architecture Document

**Version:** 1.0
**Status:** For Review
**Prepared by:** Aryan Raj
**Date:** December 2025

---

## 1. Executive Summary

NephroPlus dialysis centers raise a high volume of **billing-related resolution
requests** (bill cancellation, regeneration, correction, refunds, etc.) to the
central team. Today these are handled manually over calls, leading to delays,
inconsistent logging, and no analytics.

This document proposes an **AI Voice-Based Resolution Request System** that
integrates into the existing **Babylon HMS** (under the **RRS** module). An AI
voice agent receives the center's call, understands the request in real time,
generates a structured **Resolution Request (RR)**, stores it centrally, and
surfaces it on an analytics **dashboard** for the resolution team.

**Key Outcomes**
- Automated, 24×7 first-line call handling.
- Consistent, structured logging of every request.
- Real-time analytics and faster resolution tracking.
- Seamless fit within the Babylon RRS module.

---

## 2. Objectives

| # | Objective |
|---|-----------|
| 1 | Receive center calls via an AI voice agent (demonstrated through a browser). |
| 2 | Understand the caller's intent and extract key details during the call. |
| 3 | Auto-generate a structured Resolution Request (RR) in real time. |
| 4 | Store every RR in a central, single source of truth. |
| 5 | Provide a dashboard with analytics, charts, and status tracking. |
| 6 | Align the UI with the existing Babylon HMS (RRS module). |

---

## 3. Solution Overview

```
   ┌──────────────┐    Voice    ┌────────────┐  Understand  ┌────────────┐   Route   ┌────────────┐
   │  Center Call │ ──────────> │  AI Voice  │ ───────────> │ RR Builder │ ────────> │   Router   │
   │  (browser)   │ Speech→Text │  Agent     │ Intent + Data│(structured)│ by intent │(team/SLA)  │
   └──────────────┘             └────────────┘              └────────────┘           └─────┬──────┘
                                                                                           │ store
                                                                                           ▼
                                                                                 ┌──────────────────┐
                                                                                 │  Central Storage │
                                                                                 │  (Google Sheets) │
                                                                                 └────────┬─────────┘
                                                                                          │ read-only
                                                                                          ▼
                                                                                 ┌──────────────────┐
                                                                                 │    Dashboard     │
                                                                                 │ (Charts + Table) │
                                                                                 └──────────────────┘
```

**Design Principle:** All *understanding* (intent detection, data extraction)
happens **during the call**, not at the dashboard. The dashboard is strictly a
**read and visualize** layer — no processing load, instant rendering.

---

## 4. System Components

### 4.1 AI Voice Agent (Call Console)
Handles the live conversation with the caller.

| Stage | Phase 1 (Rapid Demo) | Phase 2 (Production) |
|-------|----------------------|----------------------|
| Speech → Text (STT) | Browser Web Speech API | Local Whisper / faster-whisper |
| Understanding (NLU) | Local LLM (Ollama · Qwen 2.5) | Same, tuned |
| Text → Speech (TTS) | Browser Speech Synthesis | Local TTS (Piper / Coqui) |

The agent follows the conversation, avoids repeating questions, and finalizes
the request once the required fields (**intent** + **bill number**) are captured.

### 4.2 RR Builder
Converts the agent's output into a structured record:

```json
{
  "rr_id":      "RR251217-A1B2C",
  "timestamp":  "2025-12-17 14:30:00",
  "center":     "Hyderabad – Banjara Hills",
  "patient":    "",
  "bill_id":    "48213",
  "intent":     "bill_correction",
  "complaint":  "<raw transcript>",
  "action":     "Correct bill amount from 5000 to 4500",
  "priority":   "normal",
  "status":     "pending",
  "source":     "voice_agent"
}
```

### 4.3 Intent Catalogue (initial set)

| Intent ID | Label | Description |
|-----------|-------|-------------|
| `bill_cancellation` | Bill Cancellation | Cancel an incorrect/duplicate bill |
| `bill_regeneration` | Bill Regeneration | Issue a new bill after cancellation |
| `bill_correction` | Bill Correction | Fix amount/details on a bill |
| `refund_request` | Refund Request | Process a refund |
| `payment_issue` | Payment Issue | Payment failure / amount mismatch |
| `insurance_tpa` | Insurance / TPA | Insurance or TPA-related query |
| `discount_request` | Discount Request | Apply discount / concession |
| `general_query` | General Query | Anything not covered above |

> This catalogue is configuration-driven and can be updated without code changes.

### 4.4 Routing Layer (Intent → Destination)

Once the voice agent identifies the **intent**, the RR must reach the **right
team / system** for resolution. A lightweight **rule-based router** maps every
intent to its owner, priority, and SLA — no manual triage required.

**Example routing rules:**

| Intent | Destination (Owner) | Default Priority | Target SLA |
|--------|--------------------|------------------|-----------|
| `bill_correction` | Billing Team | Normal | 24 h |
| `bill_cancellation` | Billing Team (approval) | High | 12 h |
| `bill_regeneration` | Billing Team | Normal | 24 h |
| `refund_request` | Finance / Refunds | High | 48 h |
| `payment_issue` | Billing Team | High | 12 h |
| `insurance_tpa` | TPA Desk | Normal | 48 h |
| `discount_request` | Billing + Approver | Normal | 24 h |
| `general_query` | Support Desk | Low | 72 h |

**Approach (phased):**

| Phase | Mechanism | Notes |
|-------|-----------|-------|
| Now | Rule-based router (config-driven) | Sets `assigned_team`, `priority`, `sla_hours` automatically |
| Now | Central storage as the work queue | Each team filters its own RRs on the dashboard |
| Future | Babylon RRS / Billing API integration | Push RRs into Babylon; auto-resolve eligible requests |

The routing table is **configuration-driven**, so owners, priorities, and SLAs
can be changed without code modifications.

### 4.5 Central Storage
- **Google Sheets** as the single source of truth (service-account based).
- **Local CSV fallback** for demo/offline operation.
- The voice agent **writes**; the dashboard **reads** — clean separation.

### 4.6 Dashboard (Analytics & Tracking)
Read-only analytics layer, styled to match the Babylon RRS module.

- **KPI cards:** Total RRs · Pending · Today's RRs · Resolved
- **Charts:** Intent distribution · Status breakdown · Center-wise volume · Daily trend · Priority split
- **RR table:** Filterable by center, date, intent, status, bill number, priority
- **Single write action:** Update RR status (e.g., Pending → Resolved)

---

## 5. UI / Design Alignment — Babylon HMS

The dashboard is designed to live inside the existing Babylon **RRS** module and
mirrors its established design language:

- **Top navigation:** `Dashboard · Billing · Guests · Operations · HR · SCM · Clinical · Quality · RRS`
- **Branding:** Babylon logo, white nav bar, blue link styling.
- **Announcement banner** below the navigation.
- **Page header:** bold blue title with breadcrumb (`Dashboard / RRS / Resolution Requests`).
- **Filter card:** standard "Filter" panel with input grid, *Apply Filter* and *Clear all*.
- **Primary action button** (blue) at the top-right.

**Reference palette:** Primary Blue `#2b6cb0`, Accent `#4a90d9`,
Announcement Red `#e74c3c`, Background `#f4f5f7`.

---

## 6. Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Backend API | FastAPI (Python) | Async, lightweight, rapid development |
| NLU / LLM | Ollama (local, Qwen 2.5) | Free, offline, strong Hinglish handling |
| Voice (STT/TTS) | Web Speech API → local models | Zero-setup demo, upgradeable |
| Storage | Google Sheets + CSV fallback | Central, accessible, low-cost |
| Frontend | HTML / CSS / Vanilla JS | No build step, fast, maintainable |
| Charts | Chart.js | Lightweight, clean visualizations |

---

## 7. API Surface

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET  | `/api/health` | Service and storage status |
| GET  | `/api/intents` | Return configured intents |
| POST | `/api/call/turn` | Process a conversation turn; store RR when complete |
| GET  | `/api/rr` | Retrieve all RRs (read-only, no processing) |
| POST | `/api/rr/status` | Update the status of an RR |
| GET  | `/api/stats` | Aggregated metrics for dashboard charts |

---

## 8. Data Flow

1. **Call initiated** → browser captures caller speech (STT).
2. **Each turn** sent to `/api/call/turn` → LLM interprets and responds (TTS).
3. **On completion** → structured RR generated → **router** assigns team/priority/SLA → written to storage.
4. **Dashboard** polls `/api/rr` and `/api/stats` → renders charts and table.
5. **Resolution team** updates status via `/api/rr/status`.

---

## 9. Delivery Phases

| Phase | Scope | Outcome |
|-------|-------|---------|
| 0 | Project skeleton, config, storage layer | Runnable backend |
| 1 | Voice agent + RR generation | Working call-to-RR flow |
| 2 | Dashboard with charts & filters | Full analytics view |
| 3 | Google Sheets integration | Production storage |
| 4 | Local STT/TTS models (optional) | Fully offline voice pipeline |

---

## 10. Security & Future Scope

- **Security:** Service-account credentials stored securely; no PII beyond
  what is required for resolution; role-based access via Babylon.
- **Future scope:**
  - Direct integration with Babylon Billing APIs (auto-resolve common requests).
  - Multilingual voice support (regional languages).
  - SLA tracking and automated escalation.
  - Telephony integration (replace browser demo with real call lines).

---

## 11. Open Decisions (for sign-off)

| # | Decision | Recommendation |
|---|----------|----------------|
| D1 | Voice: browser API first, local models later | Yes |
| D2 | Initial 8-intent catalogue | Yes |
| D3 | Charts via Chart.js | Yes |
| D4 | Frontend in Vanilla JS (no React) | Yes |
| D5 | CSV-first, Google Sheets after | Yes |
| D6 | Dashboard styled to Babylon RRS module | Yes |

---

*Prepared for internal review. Implementation begins post sign-off.*
