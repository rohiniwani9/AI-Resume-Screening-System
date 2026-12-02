const API = "http://localhost:8000";
let allResults = [];

// ── Load on page open ────────────────────────────────────────────────────
loadHistory();

document.getElementById("refreshBtn").addEventListener("click", loadHistory);
document.getElementById("searchInput").addEventListener("input", applyFilters);
document.getElementById("decisionFilter").addEventListener("change", applyFilters);

async function loadHistory() {
  document.getElementById("historyTableWrap").innerHTML =
    `<div class="loading-center" style="padding:60px">
       <div class="spinner-lg"></div><p>Loading...</p>
     </div>`;
  document.getElementById("summaryCards").innerHTML = "";

  try {
    const res  = await fetch(`${API}/api/results?limit=100`);
    const data = await res.json();
    allResults = data.results || [];
    renderSummaryCards(allResults);
    renderTable(allResults);
  } catch (err) {
    document.getElementById("historyTableWrap").innerHTML =
      `<div class="empty-state" style="color:var(--danger)">
        ⚠️ Failed to load: ${esc(err.message)}
       </div>`;
  }
}

// ── Summary cards ────────────────────────────────────────────────────────
function renderSummaryCards(rows) {
  const total    = rows.length;
  const highly   = rows.filter(r => r.final_decision?.includes("Highly")).length;
  const moderate = rows.filter(r => r.final_decision?.includes("Moderately")).length;
  const notSuit  = rows.filter(r => r.final_decision?.includes("Not")).length;

  document.getElementById("summaryCards").innerHTML = `
    <div class="sum-card"><div class="sum-num">${total}</div><div class="sum-label">Total Screened</div></div>
    <div class="sum-card"><div class="sum-num" style="color:#10B981">${highly}</div><div class="sum-label">Highly Suitable</div></div>
    <div class="sum-card"><div class="sum-num" style="color:#F59E0B">${moderate}</div><div class="sum-label">Moderately Suitable</div></div>
    <div class="sum-card"><div class="sum-num" style="color:#EF4444">${notSuit}</div><div class="sum-label">Not Suitable</div></div>`;
}

// ── Table ────────────────────────────────────────────────────────────────
function renderTable(rows) {
  const wrap = document.getElementById("historyTableWrap");

  if (!rows.length) {
    wrap.innerHTML = `<div class="empty-state">
      <p style="font-size:1.1rem;margin-bottom:8px">No screening records found</p>
      <a href="index.html" class="btn-primary" style="text-decoration:none;width:auto;display:inline-flex;padding:10px 22px">
        + Start New Request
      </a>
    </div>`;
    return;
  }

  wrap.innerHTML = `
    <div style="overflow-x:auto">
      <table class="hist-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Candidate</th>
            <th>Email</th>
            <th>Job Title</th>
            <th>Score</th>
            <th>Decision</th>
            <th>Date</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="historyTbody">
          ${rows.map((r, i) => rowHtml(r, i + 1)).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(r, idx) {
  const sc   = r.score || 0;
  const col  = scoreColor(sc);
  const date = r.created_at
    ? new Date(r.created_at).toLocaleDateString("en-US", { day: "numeric", month: "short", year: "numeric" })
    : "—";

  return `<tr id="row-${r.id}">
    <td style="color:var(--muted);font-size:.8rem">${idx}</td>
    <td>
      <div style="font-weight:600">${esc(r.candidate_name)}</div>
      <div style="font-size:.75rem;color:var(--muted)">${esc(r.resume_filename || "")}</div>
    </td>
    <td style="font-size:.82rem;color:var(--muted)">${esc(r.email || "—")}</td>
    <td style="font-size:.85rem;font-weight:500">${esc(r.job_title || "—")}</td>
    <td>
      <div class="score-bar-row">
        <div class="score-bar-bg"><div class="score-bar-fill" style="width:${sc}%;background:${col}"></div></div>
        <span class="score-val" style="color:${col}">${sc}</span>
      </div>
    </td>
    <td>${badgeHtml(r.final_decision)}</td>
    <td style="font-size:.8rem;color:var(--muted);white-space:nowrap">${date}</td>
    <td>
      <div style="display:flex;gap:5px;flex-wrap:wrap">
        <button class="btn-view" onclick="viewDetail(${r.id})">View</button>
        <a href="${API}/api/results/${r.id}/download" class="btn-dl" download title="Download Resume">⬇</a>
        <button class="btn-danger" onclick="deleteRow(${r.id})">Delete</button>
      </div>
    </td>
  </tr>`;
}

// ── Filters ───────────────────────────────────────────────────────────────
function applyFilters() {
  const search   = document.getElementById("searchInput").value.toLowerCase();
  const decision = document.getElementById("decisionFilter").value;

  const filtered = allResults.filter(r => {
    const matchSearch = !search ||
      (r.candidate_name || "").toLowerCase().includes(search) ||
      (r.email || "").toLowerCase().includes(search) ||
      (r.job_title || "").toLowerCase().includes(search);
    const matchDecision = !decision || r.final_decision === decision;
    return matchSearch && matchDecision;
  });

  renderSummaryCards(filtered);
  renderTable(filtered);
}

// ── View detail modal ────────────────────────────────────────────────────
async function viewDetail(id) {
  try {
    const res = await fetch(`${API}/api/results/${id}`);
    if (!res.ok) throw new Error("Not found");
    const r = await res.json();
    showModal(r);
  } catch {
    alert("Failed to load details.");
  }
}

function showModal(r) {
  const sc  = r.score || 0;
  const col = scoreColor(sc);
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
    <div style="margin-top:16px"><a href="${API}/api/results/${r.id}/download" class="btn-dl" download>⬇ Download Resume</a></div>`;

  document.getElementById("modal").classList.remove("hidden");
}

function closeModal() { document.getElementById("modal").classList.add("hidden"); }
document.getElementById("modal").addEventListener("click", e => {
  if (e.target === e.currentTarget) closeModal();
});

// ── Delete ────────────────────────────────────────────────────────────────
async function deleteRow(id) {
  if (!confirm("Delete this record?")) return;
  try {
    const res = await fetch(`${API}/api/results/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error();
    allResults = allResults.filter(r => r.id !== id);
    document.getElementById(`row-${id}`)?.remove();
    renderSummaryCards(allResults);
    if (!document.querySelector("#historyTbody tr")) loadHistory();
    toast("Deleted successfully", "ok");
  } catch {
    toast("Delete failed", "err");
  }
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
function toast(msg, type = "") {
  document.querySelector(".toast")?.remove();
  const t = document.createElement("div");
  t.className = `toast${type ? " toast-" + type : ""}`;
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}
