const API = "http://localhost:8000";
let files = [];

// ── Upload zone ──────────────────────────────────────────────────────────
const zone  = document.getElementById("uploadZone");
const input = document.getElementById("fileInput");

zone.addEventListener("click", () => input.click());
zone.addEventListener("dragover",  e => { e.preventDefault(); zone.classList.add("drag-over"); });
zone.addEventListener("dragleave", ()  => zone.classList.remove("drag-over"));
zone.addEventListener("drop", e => {
  e.preventDefault(); zone.classList.remove("drag-over");
  addFiles([...e.dataTransfer.files]);
});
input.addEventListener("change", () => { addFiles([...input.files]); input.value = ""; });

function addFiles(newFiles) {
  newFiles.forEach(f => {
    if (!f.name.match(/\.(pdf|docx)$/i)) { toast(`"${f.name}" skipped — PDF/DOCX only`, "err"); return; }
    if (f.size > 10 * 1024 * 1024)       { toast(`"${f.name}" skipped — exceeds 10 MB`, "err"); return; }
    if (files.length >= 50)               { toast("Max 50 files", "err"); return; }
    if (files.find(x => x.name === f.name && x.size === f.size)) return;
    files.push(f);
  });
  renderFileList();
}

function removeFile(i) { files.splice(i, 1); renderFileList(); }

function renderFileList() {
  const el = document.getElementById("fileList");
  if (!files.length) { el.innerHTML = ""; return; }
  el.innerHTML =
    `<div class="file-count">📁 ${files.length} file${files.length > 1 ? "s" : ""} selected</div>` +
    files.map((f, i) => `
      <div class="file-item">
        <span>${f.name.endsWith(".pdf") ? "📄" : "📝"}</span>
        <span class="file-name" title="${esc(f.name)}">${esc(f.name)}</span>
        <span class="file-size">${(f.size/1024).toFixed(1)} KB</span>
        <button class="file-remove" onclick="removeFile(${i})">✕</button>
      </div>`).join("");
}

// ── Clear form ───────────────────────────────────────────────────────────
document.getElementById("clearBtn").addEventListener("click", () => {
  document.getElementById("screenForm").reset();
  files = [];
  renderFileList();
});

// ── Submit ───────────────────────────────────────────────────────────────
document.getElementById("screenForm").addEventListener("submit", async e => {
  e.preventDefault();

  const jobTitle = document.getElementById("jobTitle").value.trim();
  const jobDesc  = document.getElementById("jobDesc").value.trim();
  const skills   = document.getElementById("reqSkills").value.trim();

  if (!jobTitle) { toast("Please enter a Job Title", "err"); return; }
  if (!jobDesc)  { toast("Please enter a Job Description", "err"); return; }
  if (!skills)   { toast("Please enter Required Skills", "err"); return; }
  if (!files.length) { toast("Please select at least one resume file", "err"); return; }

  const btn    = document.getElementById("submitBtn");
  const label  = btn.querySelector(".btn-label");
  const spin   = btn.querySelector(".btn-spin");
  btn.disabled = true;
  spin.classList.remove("hidden");

  const isBulk = files.length > 1;
  const messages = isBulk ? [
    `Uploading ${files.length} resumes...`,
    "Analyzing all resumes in parallel...",
    "Extracting skills & matching...",
    "Ranking candidates...",
    "Almost done...",
  ] : [
    "Reading resume...",
    "Extracting skills...",
    "Matching requirements...",
    "Scoring candidate...",
    "Almost done...",
  ];
  let msgIdx = 0;
  label.textContent = messages[0];
  const msgTimer = setInterval(() => {
    msgIdx = (msgIdx + 1) % messages.length;
    label.textContent = messages[msgIdx];
  }, 1800);

  try {
    const fd = new FormData();
    fd.append("job_title",       jobTitle);
    fd.append("job_description", jobDesc);
    fd.append("required_skills", skills);

    let data;
    if (files.length === 1) {
      fd.append("resume", files[0]);
      const res = await fetch(`${API}/api/screen`, { method: "POST", body: fd });
      data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Analysis failed");
      data._mode = "single";
    } else {
      files.forEach(f => fd.append("resumes", f));
      const res = await fetch(`${API}/api/screen/bulk`, { method: "POST", body: fd });
      data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Bulk analysis failed");
      data._mode = "bulk";
    }

    clearInterval(msgTimer);
    if (files.length === 1) {
      // single — pass ID in URL
      window.location.href = `results.html?mode=single&id=${data.id}`;
    } else {
      // bulk — pass all IDs + job title in URL
      const ids = (data.results || []).filter(r => r.id).map(r => r.id).join(",");
      const jt  = encodeURIComponent(data.job_title || "");
      window.location.href = `results.html?mode=bulk&ids=${ids}&job_title=${jt}&total=${data.total}&failed=${data.failed || 0}`;
    }

  } catch (err) {
    clearInterval(msgTimer);
    toast(err.message, "err");
    btn.disabled = false;
    label.textContent = "Analyze Resumes";
    spin.classList.add("hidden");
  }
});

// ── Utils ────────────────────────────────────────────────────────────────
function esc(s) {
  const d = document.createElement("div"); d.textContent = s; return d.innerHTML;
}
function toast(msg, type = "") {
  document.querySelector(".toast")?.remove();
  const t = document.createElement("div");
  t.className = `toast${type ? " toast-" + type : ""}`;
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 4000);
}
