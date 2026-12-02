const API    = "http://localhost:8000";
const main   = document.getElementById("resultsMain");
const params = new URLSearchParams(window.location.search);
const mode   = params.get("mode");

// var makes it a true global so inline onclick handlers can reach it
var _rMap = {};

if (!mode) {
  showError("No result data. Please go back and submit the form.");
} else if (mode === "single") {
  loadSingle(params.get("id"));
} else {
  loadBulk(params.get("ids"), params.get("job_title"), params.get("total"), params.get("failed"));
}

// ════════════════════════════════════════════════════════════════════════
//  LOAD FROM API
// ════════════════════════════════════════════════════════════════════════
async function loadSingle(id) {
  try {
    const res = await fetch(`${API}/api/results/${id}`);
    if (!res.ok) throw new Error("Result not found");
    const data = await res.json();
    renderSingle(data);
  } catch (err) {
    showError(err.message);
  }
}

async function loadBulk(idsStr, jobTitle, total, failed) {
  try {
    const ids = (idsStr || "").split(",").filter(Boolean);
    if (!ids.length) throw new Error("No result IDs found");

    const results = await Promise.all(
      ids.map(id =>
        fetch(`${API}/api/results/${id}`)
          .then(r => r.ok ? r.json() : null)
          .catch(() => null)
      )
    );

    const valid = results.filter(Boolean);
    // restore rank order by score
    valid.sort((a, b) => (b.score || 0) - (a.score || 0));
    valid.forEach((r, i) => { r.rank = i + 1; });

    renderBulk({
      job_title: decodeURIComponent(jobTitle || ""),
      total:     parseInt(total) || ids.length,
      failed:    parseInt(failed) || 0,
      results:   valid,
    });
  } catch (err) {
    showError(err.message);
  }
}

// ════════════════════════════════════════════════════════════════════════
//  SINGLE RESULT
// ════════════════════════════════════════════════════════════════════════
function renderSingle(d) {
  const sc      = d.score || 0;
  const color   = scoreColor(sc);
  const matched = d.skills_match?.matched || [];
  const missing = d.skills_match?.missing || [];

  main.innerHTML = `
    <div class="result-header">
      <div>
        <div class="result-job-title">📋 ${esc(d.job_title || "Screening Result")}</div>
        <div class="result-meta">Single candidate · Analyzed just now</div>
      </div>
      <a href="index.html" class="btn-primary" style="text-decoration:none;width:auto;padding:10px 22px">
        + New Request
      </a>
    </div>

    <div class="candidate-card">
      <div class="cand-top">
        <div class="score-circle" style="border-color:${color};color:${color}">
          <div class="score-big">${sc}</div>
          <div class="score-denom">/100</div>
        </div>
        <div class="cand-info">
          <div class="cand-name">${esc(d.candidate_name || "Unknown")}</div>
          <div class="cand-email">✉️ ${esc(d.email || "Email not found")}</div>
          ${d.location && d.location !== "Not specified" ? `<div class="cand-meta">📍 ${esc(d.location)}</div>` : ""}
          ${d.education && d.education !== "Not specified" ? `<div class="cand-meta">🎓 ${esc(d.education)}</div>` : ""}
          ${d.certifications?.length ? `<div class="cand-meta">📜 ${esc(d.certifications.join(", "))}</div>` : ""}
          <div style="margin-top:8px">${badgeHtml(d.final_decision)}</div>
        </div>
      </div>

      ${matched.length ? `
      <div class="sec-title">✅ Matched Skills</div>
      <div class="tags">${matched.map(s => `<span class="tag tag-match">${esc(s)}</span>`).join("")}</div>` : ""}

      ${missing.length ? `
      <div class="sec-title">❌ Missing Skills</div>
      <div class="tags">${missing.map(s => `<span class="tag tag-miss">${esc(s)}</span>`).join("")}</div>` : ""}

      ${d.strengths?.length ? `
      <div class="sec-title">💪 Strengths</div>
      <div class="tags">${d.strengths.map(s => `<span class="tag tag-str">${esc(s)}</span>`).join("")}</div>` : ""}

      ${d.weaknesses?.length ? `
      <div class="sec-title">⚠️ Weaknesses</div>
      <div class="tags">${d.weaknesses.map(s => `<span class="tag tag-weak">${esc(s)}</span>`).join("")}</div>` : ""}

      <div class="sec-title">📋 Justification</div>
      <div class="justification">${esc(d.justification || "")}</div>

      ${d.id ? `<div style="margin-top:18px"><a href="${API}/api/results/${d.id}/download" class="btn-dl" download>⬇ Download Resume</a></div>` : ""}
    </div>

    <div style="text-align:center;margin-top:20px">
      <a href="history.html" class="btn-outline" style="display:inline-flex">View Full History →</a>
    </div>`;
}

// ════════════════════════════════════════════════════════════════════════
//  BULK RESULTS
// ════════════════════════════════════════════════════════════════════════
function renderBulk(data) {
  const results     = data.results || [];
  const highly      = results.filter(r => r.final_decision?.includes("Highly")).length;
  const moderate    = results.filter(r => r.final_decision?.includes("Moderately")).length;
  const notSuitable = results.filter(r => r.final_decision?.includes("Not")).length;

  results.forEach((r, i) => { _rMap[i] = r; });

  main.innerHTML = `
    <div class="result-header">
      <div>
        <div class="result-job-title">📋 ${esc(data.job_title || "Bulk Screening Results")}</div>
        <div class="result-meta">${data.total} resumes analyzed · Ranked by score</div>
      </div>
      <a href="index.html" class="btn-primary" style="text-decoration:none;width:auto;padding:10px 22px">
        + New Request
      </a>
    </div>

    <div class="bulk-summary">
      <div class="sum-card"><div class="sum-num">${data.total}</div><div class="sum-label">Total</div></div>
      <div class="sum-card"><div class="sum-num" style="color:#10B981">${highly}</div><div class="sum-label">Highly Suitable</div></div>
      <div class="sum-card"><div class="sum-num" style="color:#F59E0B">${moderate}</div><div class="sum-label">Moderate</div></div>
      <div class="sum-card"><div class="sum-num" style="color:#EF4444">${notSuitable}</div><div class="sum-label">Not Suitable</div></div>
      ${data.failed ? `<div class="sum-card"><div class="sum-num" style="color:#9CA3AF">${data.failed}</div><div class="sum-label">Errors</div></div>` : ""}
    </div>

    <div class="result-table-wrap">
      <table class="result-table">
        <thead>
          <tr>
            <th>Rank</th>
            <th>Candidate</th>
            <th>Email</th>
            <th>Score</th>
            <th>Decision</th>
            <th>Matched Skills</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
          ${results.map((r, i) => {
            const rank  = r.rank || (i + 1);
            const rc    = rank <= 3 ? `rank-${rank}` : "rank-n";
            const emoji = rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : rank;
            const sc    = r.score || 0;
            const col   = scoreColor(sc);
            const mat   = (r.skills_match?.matched || []).slice(0, 3);
            return `
              <tr>
                <td><span class="rank-badge ${rc}">${emoji}</span></td>
                <td>
                  <div class="cand-cell">${esc(r.candidate_name || "Unknown")}</div>
                  <div class="cand-sub">${esc(r.resume_filename || "")}</div>
                </td>
                <td style="font-size:.8rem;color:var(--muted)">${esc(r.email || "—")}</td>
                <td>
                  <div class="score-bar-row">
                    <div class="score-bar-bg"><div class="score-bar-fill" style="width:${sc}%;background:${col}"></div></div>
                    <span class="score-val" style="color:${col}">${sc}</span>
                  </div>
                </td>
                <td>${badgeHtml(r.final_decision)}</td>
                <td>
                  <div class="tags" style="max-width:160px">
                    ${mat.map(s => `<span class="tag tag-match">${esc(s)}</span>`).join("") || "<span style='color:var(--muted);font-size:.75rem'>—</span>"}
                  </div>
                </td>
                <td>
                  <div style="display:flex;gap:5px">
                    <button class="btn-view" onclick="showModal(_rMap[${i}])">View</button>
                    ${r.id ? `<a href="${API}/api/results/${r.id}/download" class="btn-dl" download title="Download">⬇</a>` : ""}
                  </div>
                </td>
              </tr>`;
          }).join("")}
        </tbody>
      </table>
    </div>

    <div style="text-align:center;margin-top:20px">
      <a href="history.html" class="btn-outline" style="display:inline-flex">View Full History →</a>
    </div>`;
}

// ════════════════════════════════════════════════════════════════════════
//  MODAL
// ════════════════════════════════════════════════════════════════════════
function showModal(r) {
  const sc      = r.score || 0;
  const col     = scoreColor(sc);
  const matched = r.skills_match?.matched || [];
  const missing = r.skills_match?.missing || [];

  document.getElementById("modalTitle").textContent = r.candidate_name || "Candidate";
  document.getElementById("modalBody").innerHTML = `
    <div class="modal-score-row">
      <div class="score-circle" style="border-color:${col};color:${col};width:76px;height:76px">
        <div class="score-big" style="font-size:1.5rem">${sc}</div>
        <div class="score-denom">/100</div>
      </div>
      <div>
        <div style="font-size:1.1rem;font-weight:700">${esc(r.candidate_name || "Unknown")}</div>
        <div style="color:var(--muted);font-size:.85rem">✉️ ${esc(r.email || "Not found")}</div>
        ${r.location && r.location !== "Not specified" ? `<div style="color:var(--muted);font-size:.85rem">📍 ${esc(r.location)}</div>` : ""}
        ${r.education && r.education !== "Not specified" ? `<div style="color:var(--muted);font-size:.85rem">🎓 ${esc(r.education)}</div>` : ""}
        ${r.certifications?.length ? `<div style="color:var(--muted);font-size:.85rem">📜 ${esc(r.certifications.join(", "))}</div>` : ""}
        <div style="margin-top:6px">${badgeHtml(r.final_decision)}</div>
      </div>
    </div>

    ${matched.length ? `<div class="sec-title">✅ Matched Skills</div>
    <div class="tags">${matched.map(s => `<span class="tag tag-match">${esc(s)}</span>`).join("")}</div>` : ""}

    ${missing.length ? `<div class="sec-title">❌ Missing Skills</div>
    <div class="tags">${missing.map(s => `<span class="tag tag-miss">${esc(s)}</span>`).join("")}</div>` : ""}

    ${r.strengths?.length ? `<div class="sec-title">💪 Strengths</div>
    <div class="tags">${r.strengths.map(s => `<span class="tag tag-str">${esc(s)}</span>`).join("")}</div>` : ""}

    ${r.weaknesses?.length ? `<div class="sec-title">⚠️ Weaknesses</div>
    <div class="tags">${r.weaknesses.map(s => `<span class="tag tag-weak">${esc(s)}</span>`).join("")}</div>` : ""}

    <div class="sec-title">📋 Justification</div>
    <div class="justification">${esc(r.justification || "")}</div>
    ${r.id ? `<div style="margin-top:16px"><a href="${API}/api/results/${r.id}/download" class="btn-dl" download>⬇ Download Resume</a></div>` : ""}`;

  document.getElementById("modal").classList.remove("hidden");
}

function closeModal() { document.getElementById("modal").classList.add("hidden"); }
document.getElementById("modal").addEventListener("click", e => {
  if (e.target === e.currentTarget) closeModal();
});

// ════════════════════════════════════════════════════════════════════════
//  ERROR STATE
// ════════════════════════════════════════════════════════════════════════
function showError(msg) {
  main.innerHTML = `
    <div class="empty-state" style="padding:60px 20px;text-align:center">
      <div style="font-size:2.5rem;margin-bottom:16px">⚠️</div>
      <h2 style="margin-bottom:8px">Something went wrong</h2>
      <p style="color:var(--muted);margin-bottom:24px">${esc(msg)}</p>
      <a href="index.html" class="btn-primary" style="text-decoration:none;display:inline-flex;padding:12px 28px">
        ← Go Back & Retry
      </a>
    </div>`;
}

// ── Helpers ───────────────────────────────────────────────────────────────
function scoreColor(s) {
  return s >= 75 ? "#10B981" : s >= 50 ? "#F59E0B" : "#EF4444";
}
function badgeHtml(d) {
  if (!d) return "";
  const cls = d.includes("Highly") ? "badge-high" : d.includes("Moderately") ? "badge-mod" : "badge-not";
  const ico = d.includes("Highly") ? "🟢" : d.includes("Moderately") ? "🟡" : "🔴";
  return `<span class="badge ${cls}">${ico} ${esc(d)}</span>`;
}
function esc(s) {
  const d = document.createElement("div"); d.textContent = String(s ?? ""); return d.innerHTML;
}
