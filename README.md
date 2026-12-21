# NephroPlus — AI Voice RRS (Resolution Request System)

AI voice agent jo NephroPlus centers ki **billing resolution calls** handle karta
hai, call ke time hi request samajhke structured **RR** banata hai, store karta hai,
aur ek **dashboard** pe graphs + table ke saath dikhata hai.

> Full design: see **ARCHITECTURE.md** (+ PDF).

---

## Flow

```
Call (browser STT/TTS) → Voice Agent (LLM samjhe) → RR Builder → Router (team/SLA)
      → Storage (CSV / Google Sheets) → Dashboard (KPIs + charts + table)
```

Understanding **call ke time** hota hai (dashboard pe nahi). Dashboard sirf padhta hai.

---

## Run

```bash
cd nephroplus-rr
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# (optional) local LLM — behtar samajh ke liye
#   ollama serve     &
#   ollama pull qwen2.5

uvicorn api:app --reload --port 8200
```

Open: **http://localhost:8200** (lands on login)

**Demo logins:** `agent / nephro` · `admin / admin`

- **Call Console** → /call.html
- **Dashboard**    → /dashboard.html

> Ollama na ho to bhi chalega — keyword fallback se intent nikaal leta hai.
> Seed demo data: `python seed_demo.py`

---

## Structure

```
nephroplus-rr/
├── ARCHITECTURE.md / .pdf   # design doc
├── SHEETS_SETUP.md          # Google Sheets step-by-step
├── config.py                # settings + schema
├── api.py                   # FastAPI endpoints
├── core/
│   ├── intents.py           # 8 billing intents
│   ├── voice_agent.py       # LLM conversation (brain)
│   ├── rr_builder.py        # structured RR + routing
│   ├── router.py            # intent → team / priority / SLA
│   └── sheet_store.py       # Google Sheets / CSV store
├── frontend/
│   ├── call.html / call.js       # Page 1 — voice bot
│   ├── dashboard.html / .js       # Page 2 — analytics
│   └── style.css                  # Babylon-style UI
└── data/rr_tickets.csv      # local store (demo)
```

---

## API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET  | `/api/health` | service + storage status |
| GET  | `/api/intents` | configured intents |
| POST | `/api/call/turn` | one call turn → bot reply; store RR when done |
| GET  | `/api/rr` | all RRs (read-only) |
| GET  | `/api/stats` | aggregated metrics for charts |
| POST | `/api/rr/status` | update an RR's status (pending/in_progress/resolved) |
| GET  | `/api/rr/export` | download all RRs as CSV |

---

## Status

| Phase | Scope | State |
|-------|-------|-------|
| 0 | Skeleton (config, intents, router, storage, API) | ✅ Done |
| 1 | Call Console (voice bot, STT/TTS, RR card) | ✅ Done |
| 2 | Dashboard (KPIs, charts, filters, status) | ✅ Done |
| 2+ | SLA tracking, RR detail modal, team chart, CSV export | ✅ Done |
| 2++ | Login/auth, full-conversation storage, resolve-time analytics, date-range + team filters, responsive | ✅ Done |
| 3 | Google Sheets integration | ⬜ Ready (see SHEETS_SETUP.md) |
| 4 | Local STT/TTS models | ⬜ Optional |

### Pending / Future
- Google Sheets creds (Phase 3) — code already supports, bas `.env` + JSON.
- Babylon RRS/Billing API integration (production routing).
- Real telephony (abhi browser demo).
