"""HTML for the backend's home page: live status, endpoint list and a small search tester.

Kept as a Python string (not a template file) so it is always bundled on Vercel.
"""

LANDING_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JobScout API</title>
<style>
  :root { --bg:#F5F3EE; --card:#fff; --ink:#16181D; --muted:#6B6F76; --line:#E4E1D9;
          --accent:#0F6E5A; --accent-soft:#DCEFE9; --warn:#B4462B; --warn-soft:#F8E3DC; }
  * { box-sizing: border-box; }
  body { overflow-x:hidden; margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--ink); }
  main { max-width: 960px; margin: 0 auto; padding: 40px 20px 60px; }
  h1 { font-size: 30px; letter-spacing:-.8px; margin:0; font-weight:900; }
  h1 span { color: var(--accent); }
  h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .8px; color: var(--muted); margin: 34px 0 12px; }
  .sub { color: var(--muted); margin: 4px 0 24px; }
  .grid { display:grid; grid-template-columns: repeat(auto-fit,minmax(200px,1fr)); gap:12px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px; }
  .stat b { display:block; font-size: 20px; margin-top: 4px; }
  .ok { color: var(--accent); } .bad { color: var(--warn); }
  .dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; background: #bbb; }
  .dot.ok { background: var(--accent); } .dot.bad { background: var(--warn); }
  table { width:100%; border-collapse: collapse; background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden; }
  td { padding: 10px 14px; overflow-wrap: anywhere; border-top:1px solid var(--line); vertical-align: top; }
  tr:first-child td { border-top: 0; }
  code { font: 13px ui-monospace, Consolas, monospace; overflow-wrap: anywhere; }
  .m { font: 700 11px ui-monospace,Consolas,monospace; padding:2px 7px; border-radius:5px; background:var(--accent-soft); color:var(--accent); }
  form { display:flex; flex-wrap:wrap; gap:8px; }
  input, select { padding:10px 12px; border:1px solid var(--line); border-radius:10px; font-size:14px; background:#fff; flex:1 1 160px; }
  button { padding:10px 18px; border:0; border-radius:10px; background:var(--ink); color:#fff; font-weight:700; cursor:pointer; }
  button:disabled { opacity:.5; }
  .chips { display:flex; flex-wrap:wrap; gap:6px; margin:14px 0; }
  .chip { font-size:12px; font-weight:600; padding:4px 10px; border-radius:999px; background:var(--accent-soft); color:var(--accent); }
  .chip.setup { background:#ECEAE4; color:var(--muted); }
  .chip.bad { background:var(--warn-soft); color:var(--warn); }
  .job { display:block; text-decoration:none; color:inherit; margin-bottom:8px; }
  .job:hover { border-color: var(--accent); }
  .job small { color: var(--muted); }
  a { color: var(--accent); }
</style>
</head>
<body>
<main>
  <h1>job<span>scout</span> API</h1>
  <p class="sub">Flask backend for the JobScout web and mobile app. Responses are JSON; this page is for humans.</p>

  <div class="grid">
    <div class="card stat">API<b id="api"><span class="dot ok"></span>Running</b></div>
    <div class="card stat">MongoDB<b id="db"><span class="dot"></span>Checking…</b></div>
    <div class="card stat">Job sources<b id="src">…</b></div>
  </div>

  <h2>Try a search</h2>
  <div class="card">
    <form id="f">
      <input name="role" placeholder="Role, e.g. React developer" required>
      <input name="location" placeholder="Location, e.g. Bengaluru">
      <select name="country">
        <option value="india">India</option><option value="usa">USA</option><option value="uk">UK</option>
        <option value="canada">Canada</option><option value="australia">Australia</option>
        <option value="germany">Germany</option><option value="singapore">Singapore</option><option value="uae">UAE</option>
      </select>
      <button id="go">Search</button>
    </form>
    <div id="out"></div>
  </div>

  <h2>Endpoints</h2>
  <table>
    <tr><td><span class="m">GET</span></td><td><a href="/api/health"><code>/api/health</code></a></td><td>Server and database status</td></tr>
    <tr><td><span class="m">GET</span></td><td><a href="/api/sources"><code>/api/sources</code></a></td><td>Job boards and company sites that can be searched</td></tr>
    <tr><td><span class="m">GET/POST</span></td><td><code>/api/jobs/search</code></td><td><code>role, location, country, company, job_type, work_mode, experience, posted_within, min_salary, salary_only, sources, limit, refresh</code><br>
      e.g. <a href="/api/jobs/search?role=python%20developer&location=Chennai"><code>/api/jobs/search?role=python developer&amp;location=Chennai</code></a></td></tr>
    <tr><td><span class="m">POST</span></td><td><code>/api/auth/signup</code><br><code>/api/auth/login</code></td><td>Returns <code>{token, user}</code> (JWT)</td></tr>
    <tr><td><span class="m">GET</span></td><td><code>/api/auth/me</code></td><td>Current user (Bearer token)</td></tr>
    <tr><td><span class="m">GET/POST</span></td><td><code>/api/saved</code><br><span class="m">DELETE</span> <code>/api/saved/&lt;id&gt;</code></td><td>Saved jobs (Bearer token)</td></tr>
    <tr><td><span class="m">GET</span></td><td><code>/api/history</code></td><td>Last 20 searches (Bearer token)</td></tr>
  </table>
</main>
<script>
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

fetch("/api/health").then(r => r.json()).then(d => {
  $("db").innerHTML = d.database ? '<span class="dot ok"></span><span class="ok">Connected</span>'
                                 : '<span class="dot bad"></span><span class="bad">Not connected</span>';
}).catch(() => { $("db").innerHTML = '<span class="dot bad"></span><span class="bad">Error</span>'; });

fetch("/api/sources").then(r => r.json()).then(d => {
  const by = (k) => d.sources.filter(s => s.kind === k).length;
  $("src").textContent = `${by("board")} boards · ${by("company")} companies · ${by("remote-board")} remote`;
});

$("f").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = new URLSearchParams(new FormData(e.target));
  $("go").disabled = true;
  $("out").innerHTML = '<p class="sub" style="margin-top:14px">Searching job boards and company sites…</p>';
  try {
    const d = await (await fetch("/api/jobs/search?" + q)).json();
    if (d.error) throw new Error(d.error);
    const chips = Object.values(d.sources).map(s =>
      `<span class="chip ${s.ok ? "" : (s.setup || s.blocked) ? "setup" : "bad"}" title="${esc(s.error || "")}">${esc(s.label)} ${s.ok ? s.kept : s.setup ? "· needs setup" : s.blocked ? "· blocked" : "✕"}</span>`).join("");
    const jobs = d.jobs.slice(0, 15).map(j => `
      <a class="card job" href="${esc(j.url)}" target="_blank" rel="noopener">
        <b>${esc(j.title)}</b><br>
        <small>${esc(j.company)}${j.location ? " · " + esc(j.location) : ""} · ${esc(j.source)}${j.salary_text ? " · " + esc(j.salary_text) : ""}</small>
      </a>`).join("");
    $("out").innerHTML = `<p style="margin:14px 0 0"><b>${d.count} openings</b> <span class="sub">in ${(d.took_ms/1000).toFixed(1)}s${d.cached ? " (cached)" : ""}${d.count > 15 ? " · showing 15" : ""}</span></p>
      <div class="chips">${chips}</div>${jobs}`;
  } catch (err) {
    $("out").innerHTML = `<p class="bad" style="margin-top:14px">${esc(err.message)}</p>`;
  } finally {
    $("go").disabled = false;
  }
});
</script>
</body>
</html>
"""
