document.addEventListener("DOMContentLoaded", () => {
  const themeToggle = document.getElementById("themeToggle");
  const themeIcon = document.getElementById("themeIcon");
  const sampleSelect = document.getElementById("sampleSelect");
  const streamBatchBtn = document.getElementById("streamBatchBtn");
  const resetBtn = document.getElementById("resetBtn");
  const clearTableBtn = document.getElementById("clearTableBtn");
  const streamTableBody = document.getElementById("streamTableBody");
  const ringAlertsContainer = document.getElementById("ringAlertsContainer");
  const streamStatusBadge = document.getElementById("streamStatusBadge");

  // Tab elements
  const tabStreamBtn = document.getElementById("tabStreamBtn");
  const tabCasesBtn = document.getElementById("tabCasesBtn");
  const tabTopologyBtn = document.getElementById("tabTopologyBtn");
  const viewStreamPanel = document.getElementById("viewStreamPanel");
  const viewCasesPanel = document.getElementById("viewCasesPanel");
  const viewTopologyPanel = document.getElementById("viewTopologyPanel");
  const casesCountBadge = document.getElementById("casesCountBadge");
  const casesListContainer = document.getElementById("casesListContainer");
  const refreshCasesBtn = document.getElementById("refreshCasesBtn");
  const refreshTopologyBtn = document.getElementById("refreshTopologyBtn");
  const topologyCanvas = document.getElementById("topologyCanvas");
  const topologyEmpty = document.getElementById("topologyEmpty");

  // SAR Modal elements
  const sarModal = document.getElementById("sarModal");
  const sarModalBody = document.getElementById("sarModalBody");
  const closeSarModalBtn = document.getElementById("closeSarModalBtn");

  // Upload elements
  const uploadZone = document.getElementById("uploadZone");
  const fileUploadInput = document.getElementById("fileUploadInput");

  // KPI elements
  const kpiTotal = document.getElementById("kpiTotal");
  const kpiApproved = document.getElementById("kpiApproved");
  const kpiBlocked = document.getElementById("kpiBlocked");
  const kpiRings = document.getElementById("kpiRings");
  const kpiCases = document.getElementById("kpiCases");

  // Modal elements
  const txModal = document.getElementById("txModal");
  const modalBody = document.getElementById("modalBody");
  const closeModalBtn = document.getElementById("closeModalBtn");

  let loadedTransactions = [];

  function initTheme() {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    themeIcon.textContent = current === "dark" ? "☀️" : "🌙";
  }

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    themeIcon.textContent = next === "dark" ? "☀️" : "🌙";
  });

  // Tab Switching
  tabStreamBtn.addEventListener("click", () => {
    tabStreamBtn.className = "btn primary";
    tabCasesBtn.className = "btn secondary";
    tabTopologyBtn.className = "btn secondary";
    viewStreamPanel.style.display = "block";
    viewCasesPanel.style.display = "none";
    viewTopologyPanel.style.display = "none";
  });

  tabCasesBtn.addEventListener("click", () => {
    tabCasesBtn.className = "btn primary";
    tabStreamBtn.className = "btn secondary";
    tabTopologyBtn.className = "btn secondary";
    viewStreamPanel.style.display = "none";
    viewCasesPanel.style.display = "block";
    viewTopologyPanel.style.display = "none";
    renderCasesList();
  });

  tabTopologyBtn.addEventListener("click", () => {
    tabTopologyBtn.className = "btn primary";
    tabStreamBtn.className = "btn secondary";
    tabCasesBtn.className = "btn secondary";
    viewStreamPanel.style.display = "none";
    viewCasesPanel.style.display = "none";
    viewTopologyPanel.style.display = "block";
    loadAndRenderTopology();
  });

  if (refreshCasesBtn) {
    refreshCasesBtn.addEventListener("click", () => renderCasesList());
  }

  if (refreshTopologyBtn) {
    refreshTopologyBtn.addEventListener("click", () => loadAndRenderTopology());
  }

  // NetworkX Directed Topology Canvas Renderer
  async function loadAndRenderTopology() {
    if (!topologyCanvas) return;
    const ctx = topologyCanvas.getContext("2d");
    const width = topologyCanvas.width;
    const height = topologyCanvas.height;
    ctx.clearRect(0, 0, width, height);

    try {
      const res = await fetch("/api/v1/topology/graph?limit=40");
      const data = await res.json();
      if (!data.nodes || data.nodes.length === 0) {
        if (topologyEmpty) topologyEmpty.style.display = "block";
        return;
      }
      if (topologyEmpty) topologyEmpty.style.display = "none";

      const nodes = data.nodes;
      const links = data.links;
      const nodePos = {};
      const centerX = width / 2;
      const centerY = height / 2;
      const radius = Math.min(width, height) * 0.38;

      // Arrange nodes in circle/layout
      nodes.forEach((n, idx) => {
        const angle = (idx / nodes.length) * 2 * Math.PI;
        // Mule collectors placed closer to center
        const r = n.is_hub ? radius * 0.55 : radius;
        nodePos[n.id] = {
          x: centerX + r * Math.cos(angle),
          y: centerY + r * Math.sin(angle),
          node: n
        };
      });

      // Draw directed link arrows
      ctx.lineWidth = 1.5;
      links.forEach(l => {
        const p1 = nodePos[l.source];
        const p2 = nodePos[l.target];
        if (p1 && p2) {
          ctx.strokeStyle = "rgba(100, 116, 139, 0.45)";
          ctx.beginPath();
          ctx.moveTo(p1.x, p1.y);
          ctx.lineTo(p2.x, p2.y);
          ctx.stroke();

          // Arrowhead
          const dx = p2.x - p1.x;
          const dy = p2.y - p1.y;
          const angle = Math.atan2(dy, dx);
          const arrowLen = 8;
          const targetOffset = 14;
          const tx = p2.x - targetOffset * Math.cos(angle);
          const ty = p2.y - targetOffset * Math.sin(angle);

          ctx.fillStyle = "rgba(100, 116, 139, 0.7)";
          ctx.beginPath();
          ctx.moveTo(tx, ty);
          ctx.lineTo(tx - arrowLen * Math.cos(angle - Math.PI / 6), ty - arrowLen * Math.sin(angle - Math.PI / 6));
          ctx.lineTo(tx - arrowLen * Math.cos(angle + Math.PI / 6), ty - arrowLen * Math.sin(angle + Math.PI / 6));
          ctx.closePath();
          ctx.fill();
        }
      });

      // Draw nodes
      nodes.forEach(n => {
        const p = nodePos[n.id];
        if (!p) return;

        let nodeColor = "#3b82f6"; // standard peer
        if (n.role === "MONEY_MULE_COLLECTOR") nodeColor = "#eab308"; // gold
        else if (n.role === "SMURFING_DISTRIBUTOR") nodeColor = "#a855f7"; // purple

        ctx.beginPath();
        ctx.arc(p.x, p.y, n.is_hub ? 14 : 9, 0, 2 * Math.PI);
        ctx.fillStyle = nodeColor;
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Node label
        ctx.fillStyle = "var(--text)";
        ctx.font = "10px sans-serif";
        ctx.textAlign = "center";
        const cleanName = n.label.replace('ACC_', '');
        ctx.fillText(cleanName, p.x, p.y + (n.is_hub ? 24 : 18));
      });

    } catch (err) {
      console.error("Topology render error:", err);
    }
  }

  // Load sample scenarios
  async function loadSamples() {
    try {
      const res = await fetch("/api/v1/samples");
      const samples = await res.json();
      sampleSelect.innerHTML = '<option value="">-- Choose Real-World Stream --</option>';
      samples.forEach(s => {
        const opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = s.title;
        sampleSelect.appendChild(opt);
      });
      if (samples.length > 0) {
        sampleSelect.value = samples[0].id;
        loadSampleData(samples[0].id);
      }
    } catch (err) {
      console.error("Failed to load sample scenarios:", err);
    }
  }

  async function loadSampleData(sampleId) {
    if (!sampleId) return;
    try {
      const res = await fetch(`/api/v1/samples/${sampleId}`);
      loadedTransactions = await res.json();
      streamStatusBadge.textContent = `${loadedTransactions.length} events staged`;
    } catch (err) {
      console.error("Failed to load sample data:", err);
    }
  }

  sampleSelect.addEventListener("change", (e) => {
    loadSampleData(e.target.value);
  });

  // Refresh Telemetry & Cases
  async function refreshMetrics() {
    try {
      const res = await fetch("/api/v1/metrics");
      const m = await res.json();
      kpiTotal.textContent = m.total_processed;
      kpiApproved.textContent = m.approved;
      kpiBlocked.textContent = m.blocked;
      kpiRings.textContent = m.fraud_rings_detected;
      if (kpiCases) kpiCases.textContent = m.aml_cases_opened || 0;
      if (casesCountBadge) casesCountBadge.textContent = m.aml_cases_opened || 0;
    } catch (err) {
      console.error("Failed to fetch metrics:", err);
    }
  }

  // Render Fraud Ops Cases
  async function renderCasesList() {
    try {
      const res = await fetch("/api/v1/cases");
      const cases = await res.json();
      if (casesCountBadge) casesCountBadge.textContent = cases.length;
      if (kpiCases) kpiCases.textContent = cases.length;

      if (!cases.length) {
        casesListContainer.innerHTML = `
          <div style="text-align: center; color: var(--text-dim); padding: 36px;">
            No open fraud cases. Transactions with risk > 40 automatically escalate into this investigation workbench.
          </div>
        `;
        return;
      }

      casesListContainer.innerHTML = "";
      cases.forEach((c, idx) => {
        const isFrozen = c.status === "CONFIRMED_FRAUD_FROZEN";
        const isCleared = c.status === "FALSE_POSITIVE_CLEARED";
        const sevClass = c.severity === "CRITICAL_INTERCEPT" ? "pill-CRITICAL" : (c.severity === "AML_STRUCTURING" ? "pill-HIGH" : "pill-LOW");

        const card = document.createElement("div");
        card.style.background = "var(--bg-soft)";
        card.style.border = `1px solid ${isFrozen ? 'var(--red)' : (isCleared ? 'var(--green)' : 'var(--line)')}`;
        card.style.borderRadius = "8px";
        card.style.padding = "14px 16px";
        card.style.marginBottom = "10px";

        card.innerHTML = `
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <div style="display: flex; gap: 8px; align-items: center;">
              <strong style="font-size: 13px;">${c.case_id}</strong>
              <span class="badge ${sevClass}">${c.severity.replace('_', ' ')}</span>
              <span class="badge" style="font-size: 10px; background: rgba(37,99,235,0.1); color: var(--blue);">Adverse Code: ${c.adverse_action_code}</span>
            </div>
            <span style="font-size: 11px; color: var(--text-dim);">${c.created_at}</span>
          </div>

          <div style="font-size: 12.5px; color: var(--text); margin-bottom: 6px;">
            Remitter: <b>${c.sender_name}</b> (<code>${c.sender_account}</code>) · Amount: <b>$${c.amount.toLocaleString(undefined, {minimumFractionDigits: 2})}</b> · Risk Score: <b style="color: var(--red);">${c.composite_score}/100</b>
          </div>

          <p style="font-size: 12px; color: var(--text-dim); margin: 0 0 8px 0;">
            <b>Investigator Directive:</b> ${c.investigator_notes || 'Pending human-in-the-loop triage.'}
          </p>

          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div style="font-size: 11px;">
              SAR Filing Status: <b style="color: ${c.sar_filing_status === 'SAR_FILED' ? 'var(--green)' : (c.sar_filing_status === 'SAR_MANDATORY' ? 'var(--red)' : 'var(--text-dim)')};">${c.sar_filing_status}</b>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              <button class="btn pill" style="font-size: 11px; padding: 4px 10px;" onclick="window.viewSarModal('${c.case_id}')">
                📄 View FinCEN SAR (111)
              </button>
              ${!isFrozen && !isCleared ? `
                <button class="btn primary" style="font-size: 11px; padding: 4px 10px; background: var(--red);" onclick="window.resolveCase('${c.case_id}', 'CONFIRM_FRAUD_FREEZE', this)">
                  🔒 Confirm Fraud &amp; Freeze Account
                </button>
                <button class="btn ghost" style="font-size: 11px; padding: 4px 10px;" onclick="window.resolveCase('${c.case_id}', 'FALSE_POSITIVE_CLEARED', this)">
                  ✓ Clear False Positive
                </button>
              ` : `
                <span style="font-size: 11.5px; font-weight: 700; color: ${isFrozen ? 'var(--red)' : 'var(--green)'}; align-self: center;">
                  ${isFrozen ? '✅ Case Resolved: Account Frozen & SAR Filed' : '✅ Case Resolved: False Positive Cleared'}
                </span>
              `}
            </div>
          </div>
        `;
        casesListContainer.appendChild(card);
      });
    } catch (err) {
      casesListContainer.innerHTML = `<div style="color: var(--red); padding: 20px;">Error loading cases: ${err.message}</div>`;
    }
  }

  // Global view FinCEN SAR Filing action
  window.viewSarModal = async function(caseId) {
    if (!sarModal || !sarModalBody) return;
    sarModalBody.innerHTML = `<div style="text-align: center; padding: 24px; color: var(--text-dim);">Generating FinCEN Form 111 (SAR) Advisory Narrative...</div>`;
    sarModal.style.display = "grid";

    try {
      const res = await fetch(`/api/v1/cases/${caseId}/export-sar`);
      if (!res.ok) throw new Error("Failed to export SAR document");
      const sar = await res.json();

      sarModalBody.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid var(--line); padding-bottom: 12px; margin-bottom: 16px;">
          <div>
            <span style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: var(--blue);">Financial Crimes Enforcement Network (FinCEN)</span>
            <h3 style="margin: 2px 0 0 0; font-size: 18px; color: var(--text);">${sar.form_type}</h3>
          </div>
          <span class="badge pill-CRITICAL" style="font-size: 11px;">BSA/AML MANDATORY</span>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 14px; font-size: 12px;">
          <div style="background: var(--bg-soft); padding: 8px 12px; border-radius: 6px; border: 1px solid var(--line);">
            <span style="color: var(--text-dim); font-size: 10.5px;">FILING REFERENCE ID:</span>
            <div style="font-weight: 700; font-family: monospace;">${sar.filing_id}</div>
          </div>
          <div style="background: var(--bg-soft); padding: 8px 12px; border-radius: 6px; border: 1px solid var(--line);">
            <span style="color: var(--text-dim); font-size: 10.5px;">FILING DATE &amp; TIME:</span>
            <div style="font-weight: 700;">${sar.filing_date}</div>
          </div>
          <div style="background: var(--bg-soft); padding: 8px 12px; border-radius: 6px; border: 1px solid var(--line);">
            <span style="color: var(--text-dim); font-size: 10.5px;">REPORTING INSTITUTION:</span>
            <div style="font-weight: 600;">${sar.filing_institution}</div>
          </div>
          <div style="background: var(--bg-soft); padding: 8px 12px; border-radius: 6px; border: 1px solid var(--line);">
            <span style="color: var(--text-dim); font-size: 10.5px;">TOTAL SUSPICIOUS AMOUNT:</span>
            <div style="font-weight: 700; color: var(--red);">$${Number(sar.total_suspicious_amount_usd).toLocaleString(undefined, {minimumFractionDigits: 2})} USD</div>
          </div>
        </div>

        <div style="margin-bottom: 12px;">
          <span style="font-size: 11px; font-weight: 700; color: var(--text-dim); text-transform: uppercase;">Activity Classifications:</span>
          <div style="display: flex; gap: 6px; margin-top: 4px; flex-wrap: wrap;">
            ${sar.suspicious_activity_classification.map(c => `<span class="badge pill-HIGH" style="font-size: 10.5px;">${c}</span>`).join('')}
          </div>
        </div>

        <div style="margin-bottom: 14px;">
          <span style="font-size: 11px; font-weight: 700; color: var(--text-dim); text-transform: uppercase;">Formal Chronological Legal Narrative:</span>
          <div style="background: var(--bg-soft); border: 1px solid var(--line); border-radius: 6px; padding: 12px; font-family: monospace; font-size: 11.5px; line-height: 1.5; white-space: pre-wrap; color: var(--text); max-height: 220px; overflow-y: auto; margin-top: 4px;">${sar.chronological_narrative}</div>
        </div>

        <div style="border-top: 1px solid var(--line); padding-top: 12px; display: flex; justify-content: space-between; align-items: center;">
          <div style="font-size: 11px; color: var(--text-dim);">
            Authorized Signatory: <b>${sar.bsa_compliance_officer_signature}</b>
          </div>
          <div style="display: flex; gap: 8px;">
            <button class="btn pill" onclick="navigator.clipboard.writeText(${JSON.stringify(sar.chronological_narrative)}); alert('FinCEN Form 111 narrative copied to clipboard!');">
              📋 Copy Narrative
            </button>
            <button class="btn primary" style="font-size: 11.5px;" onclick="alert('SAR Filing ${sar.filing_id} successfully serialized to BSA E-Filing XML format!');">
              📤 Submit to BSA E-Filing
            </button>
          </div>
        </div>
      `;
    } catch (err) {
      sarModalBody.innerHTML = `<div style="color: var(--red); padding: 20px;">Failed to load SAR narrative: ${err.message}</div>`;
    }
  };

  if (closeSarModalBtn) {
    closeSarModalBtn.addEventListener("click", () => {
      sarModal.style.display = "none";
    });
  }

  window.resolveCase = async function(caseId, action, btn) {
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Processing...";
    }
    try {
      const res = await fetch(`/api/v1/cases/${caseId}/resolve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: action })
      });
      const data = await res.json();
      alert(`Case Updated!\n${data.updated_case.investigator_notes}`);
      renderCasesList();
      refreshMetrics();
    } catch (err) {
      alert("Error updating case: " + err.message);
      if (btn) btn.disabled = false;
    }
  };

  // File Upload Handlers
  uploadZone.addEventListener("click", () => fileUploadInput.click());

  uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("dragover");
  });

  uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("dragover");
  });

  uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  });

  fileUploadInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleFileUpload(e.target.files[0]);
    }
  });

  async function handleFileUpload(file) {
    streamStatusBadge.textContent = `Uploading ${file.name}...`;
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/v1/upload-stream", {
        method: "POST",
        body: formData
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Upload failed");
      }

      const results = await res.json();
      streamStatusBadge.textContent = `Streaming ${results.length} uploaded events`;

      clearEmptyRow();
      for (const evalRes of results) {
        appendTransactionRow(evalRes);
        if (evalRes.is_circular_ring_participant) {
          appendRingAlert(evalRes);
        }
        await refreshMetrics();
        await new Promise(r => setTimeout(r, 200));
      }
      streamStatusBadge.textContent = "Upload evaluation complete";
    } catch (err) {
      alert("File upload error: " + err.message);
      streamStatusBadge.textContent = "Upload failed";
    } finally {
      fileUploadInput.value = "";
    }
  }

  // Clear Stream
  clearTableBtn.addEventListener("click", () => {
    streamTableBody.innerHTML = `
      <tr class="empty-row">
        <td colspan="7" style="text-align: center; color: var(--text-dim); padding: 36px;">
          Stream cleared. Select a scenario or upload a dataset to begin.
        </td>
      </tr>
    `;
    ringAlertsContainer.innerHTML = "";
  });

  // Reset Sentinel State
  resetBtn.addEventListener("click", async () => {
    await fetch("/api/v1/reset", { method: "POST" });
    clearTableBtn.click();
    refreshMetrics();
    renderCasesList();
  });

  function clearEmptyRow() {
    const empty = streamTableBody.querySelector(".empty-row");
    if (empty) empty.remove();
    if (streamTableBody.innerHTML.includes("Select a pre-loaded scenario")) {
      streamTableBody.innerHTML = "";
    }
  }

  // Ingest & Stream Batch
  streamBatchBtn.addEventListener("click", async () => {
    if (!loadedTransactions.length) {
      alert("No transactions available in current scenario.");
      return;
    }

    streamBatchBtn.disabled = true;
    streamBatchBtn.textContent = "⚡ Streaming Events...";
    streamStatusBadge.textContent = `Streaming ${loadedTransactions.length} events...`;

    clearEmptyRow();

    for (const txn of loadedTransactions) {
      try {
        const res = await fetch("/api/v1/evaluate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(txn)
        });
        const evalRes = await res.json();
        appendTransactionRow(evalRes);
        if (evalRes.is_circular_ring_participant) {
          appendRingAlert(evalRes);
        }
        await refreshMetrics();
        await new Promise(r => setTimeout(r, 250));
      } catch (err) {
        console.error("Error evaluating transaction:", err);
      }
    }

    streamBatchBtn.disabled = false;
    streamBatchBtn.textContent = "▶ Ingest & Evaluate Stream";
    streamStatusBadge.textContent = "Stream complete";
  });

  // Append Rich Table Row
  function appendTransactionRow(r) {
    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";

    const scoreColor = r.composite_fraud_score > 70 ? "var(--red)" : (r.composite_fraud_score > 40 ? "var(--orange)" : "var(--green)");
    const primaryFinding = r.breakdown.find(b => b.flagged)?.description || r.breakdown[0].description;
    const ledgerShort = r.ledger_hash ? (r.ledger_hash.substring(0, 10) + "…") : r.txn_id;

    // Attribution breakdown string
    const attr = r.factor_attribution || {};
    const attrPill = `Stat: ${attr.statistical_pct || 33}% | Vel: ${attr.velocity_pct || 33}% | Graph: ${attr.graph_topology_pct || 34}%`;

    tr.innerHTML = `
      <td>
        <div style="font-weight: 700; font-size: 12px;">${r.txn_id}</div>
        <a href="${r.audit_link || '#'}" target="_blank" class="ledger-badge" title="Cryptographic Ledger Audit Link">
          🔗 ${ledgerShort}
        </a>
      </td>
      <td>
        <div class="party-title">${r.sender_name || r.sender_account}</div>
        <div class="party-sub">➔ ${r.receiver_name || r.receiver_account}</div>
      </td>
      <td>
        <span class="category-chip">${r.category || "Commercial"}</span>
      </td>
      <td style="font-weight: 700; font-size: 13px;">
        $${r.amount.toLocaleString(undefined, {minimumFractionDigits: 2})}
      </td>
      <td>
        <span class="decision-tag tag-${r.risk_decision}">${r.risk_decision}</span>
        <div style="font-size: 11px; font-weight: 800; color: ${scoreColor}; margin-top: 2px;">
          ${r.composite_fraud_score}/100
        </div>
        <div style="font-size: 9.5px; font-weight: 700; color: var(--text-dim); margin-top: 2px;">
          ${r.adverse_action_code || 'CLEAR'}
        </div>
      </td>
      <td style="color: var(--blue); font-weight: 700;">
        ${r.latency_ms} ms
      </td>
      <td style="font-size: 12px; color: var(--text-dim);">
        <div style="color: var(--text); font-weight: 600; margin-bottom: 2px;">${r.purpose || "Payment Remittance"}</div>
        <div style="font-size: 11px;">${primaryFinding}</div>
        <div style="font-size: 10px; color: var(--text-dim); margin-top: 2px;">📊 Attribution: ${attrPill}</div>
      </td>
    `;

    // Click to open transaction details modal
    tr.addEventListener("click", (e) => {
      if (e.target.tagName !== "A" && e.target.tagName !== "BUTTON") {
        openTxModal(r);
      }
    });

    streamTableBody.insertBefore(tr, streamTableBody.firstChild);
  }

  // Ring Alert Box
  function appendRingAlert(r) {
    const alertBox = document.createElement("div");
    alertBox.className = "ring-card";
    const cycleStr = r.detected_cycle ? r.detected_cycle.join(" ➔ ") : `${r.sender_account} ➔ ${r.receiver_account}`;

    alertBox.innerHTML = `
      <h4>🚨 Coordinated Carousel Tax Fraud Ring Intercepted</h4>
      <p style="font-size:12.5px; color:var(--text);">
        Transaction <b>${r.txn_id}</b> ($${r.amount.toLocaleString()}) completed an artificial circular settlement loop between shell entities.
      </p>
      <div class="ring-topology">
        <strong>NetworkX Cycle Topology:</strong> ${cycleStr}
      </div>
    `;
    ringAlertsContainer.insertBefore(alertBox, ringAlertsContainer.firstChild);
  }

  // Modal Details
  function openTxModal(r) {
    modalBody.innerHTML = `
      <h3 style="font-size: 18px; margin-bottom: 12px;">Payment Audit &amp; Ledger Receipt</h3>
      <div style="background: var(--bg-soft); padding: 14px; border-radius: 8px; border: 1px solid var(--line); margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Transaction ID:</span>
          <strong style="font-family: monospace;">${r.txn_id}</strong>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Adverse Action Code:</span>
          <strong style="font-family: monospace; color: var(--red);">${r.adverse_action_code || 'CLEAR'}</strong>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Ledger Hash:</span>
          <strong style="font-family: monospace; color: var(--blue);">${r.ledger_hash || "0x9c33f2a18d0e7b45"}</strong>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Parties:</span>
          <strong>${r.sender_name} ➔ ${r.receiver_name}</strong>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Amount:</span>
          <strong style="font-size: 15px;">$${r.amount.toLocaleString(undefined, {minimumFractionDigits: 2})} ${r.currency || "USD"}</strong>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
          <span style="font-size: 12px; color: var(--text-dim);">Purpose:</span>
          <span>${r.purpose}</span>
        </div>
        <div style="display: flex; justify-content: space-between;">
          <span style="font-size: 12px; color: var(--text-dim);">Regulatory Advice:</span>
          <span style="font-size: 11.5px; color: var(--amber); font-weight: 600;">${r.regulatory_reporting_advice || 'Standard clearance.'}</span>
        </div>
      </div>

      <h4 style="font-size: 14px; margin-bottom: 8px;">Multi-Dimensional Sentinel Detector Breakdown</h4>
      <div style="display: flex; flex-direction: column; gap: 8px;">
        ${r.breakdown.map(b => `
          <div style="background: var(--panel); border: 1px solid var(--line); padding: 10px; border-radius: 6px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
              <strong>${b.detector}</strong>
              <span class="badge ${b.flagged ? 'pill-CRITICAL' : 'pill-LOW'}">${b.flagged ? 'FLAGGED' : 'NORMAL'} (${b.risk_score}/100)</span>
            </div>
            <p style="font-size: 12px; color: var(--text-dim); margin: 0;">${b.description}</p>
          </div>
        `).join("")}
      </div>

      <div style="margin-top: 16px; text-align: right;">
        <a href="${r.audit_link || '#'}" target="_blank" class="btn primary" style="font-size: 12px;">
          🔗 View Public Ledger Explorer
        </a>
      </div>
    `;
    txModal.style.display = "grid";
  }

  closeModalBtn.addEventListener("click", () => {
    txModal.style.display = "none";
  });

  window.addEventListener("click", (e) => {
    if (e.target === txModal) txModal.style.display = "none";
    if (e.target === sarModal) sarModal.style.display = "none";
  });

  initTheme();
  loadSamples();
  refreshMetrics();
});
