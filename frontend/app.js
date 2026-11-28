const STORAGE_KEY = "flightguard_api_base_url";
const DEFAULT_API_BASE = window.FLIGHTGUARD_API_URL || "http://127.0.0.1:8000";

const PRESETS = {
  nominal: {
    aircraft_id: "FG-A320-01",
    operating_hours: 1200,
    vibration_level: 1.05,
    egt_celsius: 615,
    ambient_temp_c: 22,
  },
  elevated: {
    aircraft_id: "FG-B737-04",
    operating_hours: 3400,
    vibration_level: 2.55,
    egt_celsius: 755,
    ambient_temp_c: 37,
  },
  critical: {
    aircraft_id: "FG-A350-09",
    operating_hours: 4950,
    vibration_level: 4.15,
    egt_celsius: 865,
    ambient_temp_c: 44,
  },
};

const apiInput = document.getElementById("apiBaseUrl");
const checkHealthBtn = document.getElementById("checkHealthBtn");
const healthBadge = document.getElementById("healthBadge");
const auditForm = document.getElementById("auditForm");
const runAuditBtn = document.getElementById("runAuditBtn");
const refreshAuditsBtn = document.getElementById("refreshAuditsBtn");
const statusMessage = document.getElementById("statusMessage");
const riskTierBadge = document.getElementById("riskTierBadge");
const riskProbValue = document.getElementById("riskProbValue");
const rulHoursValue = document.getElementById("rulHoursValue");
const maintenanceWindowValue = document.getElementById("maintenanceWindowValue");
const driversList = document.getElementById("driversList");
const auditSummaryText = document.getElementById("auditSummaryText");
const tierFilter = document.getElementById("tierFilter");
const auditsTableBody = document.getElementById("auditsTableBody");

function getApiBase() {
  const raw = (apiInput.value || "").trim().replace(/\/+$/, "");
  return raw || DEFAULT_API_BASE;
}

function setStatus(text, isError = false) {
  statusMessage.textContent = text;
  statusMessage.style.color = isError ? "#f87171" : "#93a4be";
}

function applyTierStyle(el, tier) {
  el.className = "badge";
  const normalized = String(tier || "").toUpperCase();
  if (normalized === "CRITICAL") {
    el.classList.add("badge-critical");
  } else if (normalized === "ELEVATED" || normalized === "MODERATE") {
    el.classList.add("badge-elevated");
  } else if (normalized === "NOMINAL") {
    el.classList.add("badge-nominal");
  } else {
    el.classList.add("badge-neutral");
  }
}

function renderAuditResult(audit) {
  const probPct = (Number(audit.risk_probability || 0) * 100).toFixed(1);
  riskProbValue.textContent = `${probPct}%`;
  rulHoursValue.textContent = `${Number(audit.rul_hours || 0).toFixed(1)} h`;
  maintenanceWindowValue.textContent = audit.maintenance_window || "—";
  riskTierBadge.textContent = audit.risk_tier || "UNKNOWN";
  applyTierStyle(riskTierBadge, audit.risk_tier);

  const drivers = Array.isArray(audit.top_drivers) ? audit.top_drivers : [];
  if (drivers.length === 0) {
    driversList.innerHTML = '<li class="muted">No feature attribution data available.</li>';
  } else {
    driversList.innerHTML = drivers
      .map(
        (d) => `
          <li>
            <span>${escapeHtml(d.label || d.feature)}</span>
            <strong>${Number(d.contribution_pct || 0).toFixed(1)}%</strong>
          </li>
        `
      )
      .join("");
  }

  auditSummaryText.textContent = audit.audit_summary || "Audit completed.";
}

function renderAuditsTable(rows) {
  if (!Array.isArray(rows) || rows.length === 0) {
    auditsTableBody.innerHTML =
      '<tr><td colspan="8" class="muted">No saved audits found for this filter.</td></tr>';
    return;
  }

  auditsTableBody.innerHTML = rows
    .map((row) => {
      const riskPct = (Number(row.risk_probability || 0) * 100).toFixed(1);
      const ts = row.created_at ? new Date(row.created_at).toLocaleString() : "—";
      const tier = String(row.risk_tier || "NOMINAL").toUpperCase();
      let badgeClass = "badge-neutral";
      if (tier === "CRITICAL") badgeClass = "badge-critical";
      else if (tier === "ELEVATED" || tier === "MODERATE") badgeClass = "badge-elevated";
      else if (tier === "NOMINAL") badgeClass = "badge-nominal";

      return `
        <tr>
          <td><strong>${escapeHtml(row.aircraft_id)}</strong></td>
          <td>${riskPct}%</td>
          <td><span class="badge ${badgeClass}">${escapeHtml(tier)}</span></td>
          <td>${Number(row.rul_hours || 0).toFixed(1)}</td>
          <td>${escapeHtml(row.maintenance_window || "—")}</td>
          <td>${Number(row.egt_celsius || 0).toFixed(1)}</td>
          <td>${Number(row.vibration_level || 0).toFixed(2)}</td>
          <td class="muted">${escapeHtml(ts)}</td>
        </tr>
      `;
    })
    .join("");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

async function checkHealth() {
  const base = getApiBase();
  localStorage.setItem(STORAGE_KEY, base);
  healthBadge.textContent = "Checking...";
  healthBadge.className = "badge badge-neutral";

  try {
    const res = await fetch(`${base}/health`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const dbMode = data.database?.backend || "db";
    healthBadge.textContent = `ONLINE (${dbMode})`;
    healthBadge.className = "badge badge-nominal";
  } catch (err) {
    healthBadge.textContent = "OFFLINE";
    healthBadge.className = "badge badge-critical";
    setStatus(`Cannot reach backend at ${base}: ${err.message}`, true);
  }
}

async function loadAudits() {
  const base = getApiBase();
  const tier = tierFilter.value;
  const query = tier && tier !== "ALL" ? `?limit=25&risk_tier=${encodeURIComponent(tier)}` : "?limit=25";

  try {
    const res = await fetch(`${base}/audits${query}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const rows = await res.json();
    renderAuditsTable(rows);
  } catch (err) {
    auditsTableBody.innerHTML = `<tr><td colspan="8" class="muted">Failed to load history: ${escapeHtml(
      err.message
    )}</td></tr>`;
  }
}

auditForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const base = getApiBase();
  localStorage.setItem(STORAGE_KEY, base);

  const payload = {
    aircraft_id: document.getElementById("aircraftId").value.trim(),
    operating_hours: Number(document.getElementById("operatingHours").value),
    vibration_level: Number(document.getElementById("vibrationLevel").value),
    egt_celsius: Number(document.getElementById("egtCelsius").value),
    ambient_temp_c: Number(document.getElementById("ambientTempC").value),
  };

  runAuditBtn.disabled = true;
  setStatus("Running telemetry & XAI audit...");

  try {
    const res = await fetch(`${base}/audit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || `HTTP ${res.status}`);
    }
    const audit = await res.json();
    renderAuditResult(audit);
    setStatus(`Audit saved for ${audit.aircraft_id} (ID: ${audit.id || "n/a"}).`);
    await loadAudits();
  } catch (err) {
    setStatus(`Audit failed: ${err.message}`, true);
  } finally {
    runAuditBtn.disabled = false;
  }
});

document.querySelectorAll(".chip[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const p = PRESETS[btn.dataset.preset];
    if (!p) return;
    document.getElementById("aircraftId").value = p.aircraft_id;
    document.getElementById("operatingHours").value = p.operating_hours;
    document.getElementById("vibrationLevel").value = p.vibration_level;
    document.getElementById("egtCelsius").value = p.egt_celsius;
    document.getElementById("ambientTempC").value = p.ambient_temp_c;
    setStatus(`Loaded ${btn.dataset.preset.toUpperCase()} preset.`);
  });
});

checkHealthBtn.addEventListener("click", checkHealth);
refreshAuditsBtn.addEventListener("click", loadAudits);
tierFilter.addEventListener("change", loadAudits);

apiInput.value = localStorage.getItem(STORAGE_KEY) || DEFAULT_API_BASE;
checkHealth();
loadAudits();