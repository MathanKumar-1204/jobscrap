# JobScout

Search job openings across job boards and company career sites at once. It's one React Native (Expo) codebase that runs as a **website, Android app and iOS app**, with a **Flask** API backed by **MongoDB**.

```
JOb/
├── backend/            Flask API (deploy this folder to Vercel)
│   ├── app.py          routes: search, auth, saved jobs, history
│   ├── db.py           MongoDB connection + indexes
│   ├── scrapers/       one module per source, run in parallel
│   └── vercel.json
└── frontend/           Expo app (web + Android + iOS)
    ├── App.tsx         tabs: Search / Saved / Account
    └── src/            api client, auth, screens, components
```

## Where jobs come from

| Kind | Sources | How |
|---|---|---|
| Job boards | **LinkedIn**, **Glassdoor**, **Google Jobs** (Naukri, SimplyHired, Instahyre, Jooble, company sites…), **Indeed** (opt-in) | LinkedIn guest API; Glassdoor and Google Jobs through [JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) (licensed Google for Jobs data, needs `JSEARCH_API_KEY`); Indeed's search page directly |
| Company career sites | **Accenture**, NVIDIA, Salesforce, Adobe, Intel, HP, PwC, Mastercard, Stripe, Airbnb, Palantir | The companies' own applicant-tracking-system APIs (Workday, Greenhouse, Lever) |
| Remote boards | Remotive, RemoteOK, Jobicy, Arbeitnow | Free public JSON APIs |

Every source runs in parallel with a 25 s deadline. If one is blocked or slow, the others still return, and the app shows a red ✕ chip for the failed source (tap it to see why). Results are de-duplicated across sources, ranked by how well the title matches, and cached in MongoDB for 30 minutes (5 minutes if a source failed).

**Search fields:** role/keywords, location, company, country, job type (full-time, part-time, contract, internship, temporary), work mode (remote, hybrid, on-site), experience (entry, mid, senior), date posted, minimum yearly pay, "only jobs that show pay", and which sources to search. You can sort results by best match, newest or highest pay.

### Limits

- **Glassdoor and Google Jobs** need `JSEARCH_API_KEY`, because Glassdoor blocks servers with `403`:
  1. Sign up at [rapidapi.com](https://rapidapi.com), open the **JSearch** API and subscribe to the free plan (200 requests a month).
  2. Copy your `x-rapidapi-key` into `backend/.env` as `JSEARCH_API_KEY=...` and into Vercel's environment variables.
  3. Restart the backend. Each search uses one request for Glassdoor and one for Google Jobs, and repeat searches are served from the MongoDB cache for 30 minutes. Untick one of them to save quota.

  Without the key, both show **needs setup** and the other sources still work.
- **Indeed** has no public API, blocks most server traffic and no longer shares its listings with Google for Jobs. It's off by default. You can still tick it, which sometimes works from a home connection; when blocked it shows **blocked**. Many of the same openings reach the app via LinkedIn and Google Jobs.
- **LinkedIn** rate-limits heavy use (`429`). It recovers after a minute or two.
- **Infosys, TCS, Wipro, Cognizant, Naukri**: their career sites block automated access (Access Denied / reCAPTCHA). Their openings still show up through LinkedIn/Indeed; type the name in the **Company** field to narrow the results to them.
- Scraping can break when a site changes its HTML. Each source lives in its own file in `backend/scrapers/`, so a fix stays local. Check each site's terms of service before relying on it in production.

### Adding a company

Most large employers use Workday, Greenhouse or Lever. Add one line to `COMPANIES` in [backend/scrapers/company_sites.py](backend/scrapers/company_sites.py):

```python
"Accenture": ("workday", {"tenant": "accenture", "wd": "wd103", "site": "AccentureCareers"}),
"Stripe":    ("greenhouse", {"board": "stripe"}),
```

For Workday, copy `tenant`, `wd` and `site` from the careers URL: `https://accenture.wd103.myworkdayjobs.com/AccentureCareers`.

## Run locally

**Backend** (Python 3.10+):

```powershell
cd backend
pip install -r requirements.txt
copy .env.example .env   # then fill in MONGODB_URI and JWT_SECRET
python app.py            # http://localhost:5000
```

**Frontend** (Node 18+):

```powershell
cd frontend
npm install
copy .env.example .env   # EXPO_PUBLIC_API_URL=http://localhost:5000
npm run web              # website at http://localhost:8081
npx expo start           # scan the QR code with Expo Go for Android/iOS
```

On a physical phone, `localhost` means the phone itself. Set `EXPO_PUBLIC_API_URL` to your computer's LAN IP (e.g. `http://192.168.1.20:5000`) or to the deployed Vercel URL. The Android emulator automatically uses `10.0.2.2`.

## Deploy

### Backend → Vercel

1. Push the repo to GitHub. In Vercel, create a **New Project**, import the repo, and set **Root Directory = `backend`**.
2. Under **Environment Variables**, add `MONGODB_URI`, `MONGODB_DB=jobfinder`, `JWT_SECRET` (a long random string) and optionally `CORS_ORIGINS` (your website URL).
3. In MongoDB Atlas, open **Network Access** and allow `0.0.0.0/0`. Vercel has no fixed IPs.
4. Deploy, then open `https://<your-backend>.vercel.app/api/health`. It should return `"database": true`.

`vercel.json` builds `app.py` with `@vercel/python` and routes every path to it, keeping the original URL so Flask's routes match. A typical search takes 4–10 s.

If you get a **404**, open any URL on the backend: the JSON shows the `path` Flask received. Also check that **Root Directory** is `backend` and that the deployment includes the latest `vercel.json`.

### Website → Vercel

1. Create a second Vercel project from the same repo with **Root Directory = `frontend`**. [frontend/vercel.json](frontend/vercel.json) already sets the build: it runs `npx expo export -p web` and serves the `dist` folder, with every path falling back to `index.html`.
2. The backend URL comes from [frontend/.env.production](frontend/.env.production) (`EXPO_PUBLIC_API_URL=https://jobscrap-steel.vercel.app`). Change it there, or override it with an `EXPO_PUBLIC_API_URL` environment variable in Vercel, then redeploy.

Without `vercel.json`, Vercel serves the raw `index.ts` source and the browser offers to **download** it instead of showing the site.

### Android / iOS apps

```powershell
cd frontend
npm install -g eas-cli
eas build -p android   # or: eas build -p ios
```

Set `EXPO_PUBLIC_API_URL` in `eas.json` (or as an EAS secret) so the app talks to the Vercel backend.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | `{status, database}` |
| GET | `/api/sources` | available sources and which are on by default |
| GET/POST | `/api/jobs/search` | `role, location, country, company, job_type, work_mode, experience, posted_within, min_salary, salary_only, sources[], limit, refresh` |
| POST | `/api/auth/signup` · `/api/auth/login` | returns `{token, user}` (JWT, 30 days) |
| GET | `/api/auth/me` | Bearer token |
| GET/POST | `/api/saved` · DELETE `/api/saved/<id>` | saved jobs (Bearer token) |
| GET | `/api/history` | last 20 searches (Bearer token) |

## Database

The app uses its **own** database, `jobfinder` (set by `MONGODB_DB`), with the collections `users`, `saved_jobs`, `searches` and `search_cache` (TTL-expired). The `signup` database named in the connection string already belongs to other apps on the same cluster, so JobScout doesn't touch it.

`backend/.env` holds the database password and is git-ignored. Keep it out of commits and set it in Vercel's environment variables instead.
