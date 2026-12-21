# Google Sheets Setup — NephroPlus RRS

Abhi system **local CSV** pe chal raha hai (demo). Google Sheets pe switch karne
ke liye ye steps follow karo — **code change bilkul nahi karna**, bas creds + ID.

---

## Step 1 — Google Cloud project + Service Account (free)

1. Jao: https://console.cloud.google.com/
2. Upar se ek **New Project** banao (naam: `nephroplus-rrs`).
3. Left menu → **APIs & Services → Library** → search **"Google Sheets API"** → **Enable**.
   - (Optional) **"Google Drive API"** bhi enable kar do.
4. **APIs & Services → Credentials → Create Credentials → Service Account**.
   - Name: `rrs-writer` → Create → role zaroori nahi → Done.
5. Us service account pe click → **Keys** tab → **Add Key → Create new key → JSON** → Download.
6. Downloaded JSON ko rename karke yahan rakho:

   ```
   /Users/aryanraj232/nephroplus-rr/service_account.json
   ```

---

## Step 2 — Google Sheet banao aur share karo

1. https://sheets.google.com → naya blank sheet → naam: `NephroPlus RR`.
2. URL se **Sheet ID** copy karo:

   ```
   https://docs.google.com/spreadsheets/d/<<< YE PART Sheet ID hai >>>/edit
   ```

3. `service_account.json` kholo → usme ek `client_email` field hai
   (jaise `rrs-writer@nephroplus-rrs.iam.gserviceaccount.com`).
4. Sheet me **Share** button → us `client_email` ko **Editor** access do.
   *(Ye step zaroori hai — warna "permission denied" aayega.)*

---

## Step 3 — `.env` file banao

`/Users/aryanraj232/nephroplus-rr/.env` me ye daalo:

```env
GOOGLE_SHEET_ID=yahan_apni_sheet_id_paste_karo
GOOGLE_SA_FILE=/Users/aryanraj232/nephroplus-rr/service_account.json
SHEET_TAB=RR_Tickets
```

---

## Step 4 — Restart karke verify

```bash
cd /Users/aryanraj232/nephroplus-rr
source venv/bin/activate
uvicorn api:app --reload --port 8200
```

Phir check:

```bash
curl -s localhost:8200/api/health
# storage ab "google_sheets" dikhna chahiye (pehle "local_csv" tha)
```

Call karke ek RR banao → Google Sheet me **RR_Tickets** tab apne aap ban jaayega
aur row add ho jaayegi. Dashboard bhi usi sheet se padhega.

---

## Kaise pata chale switch ho gaya?

| | Local (ab) | Google Sheets (baad me) |
|---|---|---|
| `/api/health` storage | `local_csv` | `google_sheets` |
| Top-nav badge | ● Local (demo) | ● Google Sheets |
| Data kahan | `data/rr_tickets.csv` | aapki Google Sheet |

> **Note:** Agar `service_account.json` ya Sheet ID na ho, system apne aap
> local CSV pe wapas gir jaata hai — kuch crash nahi hoga.
