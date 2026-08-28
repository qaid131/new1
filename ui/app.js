// State Management
const state = {
  records: [],
  statistics: null,
  codes: { departments: [], accounts: [], payment_methods: [], proof_types: [], statuses: [] },
  backups: [],
  file_info: null,
  faqData: { synonyms: {}, stages: [], faqs: [], wizards: [] },
  faqLogs: [],
  chatHistory: [],
  selectedIds: new Set(),
  sortCol: "expense_date",
  sortAsc: false,
  charts: {
    monthly: null,
    dept: null,
    account: null,
    payment: null
  }
};

// Utilities
const formatCurrency = (val) => {
  return "₩" + (Number(val) || 0).toLocaleString("ko-KR");
};

const formatNumber = (val) => {
  return (Number(val) || 0).toLocaleString("ko-KR");
};

const getCurrentTimeStr = () => {
  const d = new Date();
  let hours = d.getHours();
  const minutes = String(d.getMinutes()).padStart(2, "0");
  const ampm = hours >= 12 ? "오후" : "오전";
  hours = hours % 12 || 12;
  return `${ampm} ${hours}:${minutes}`;
};

const showToast = (message, type = "success") => {
  const container = document.getElementById("toastContainer");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  
  let icon = "✓";
  if (type === "error") icon = "⚠️";
  if (type === "info") icon = "ℹ️";
  
  toast.innerHTML = `<span>${icon}</span><span>${message.replace(/\n/g, "<br>")}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
};

// API Bridge Caller
const callApi = async (methodName, ...args) => {
  try {
    if (window.pywebview && window.pywebview.api && typeof window.pywebview.api[methodName] === "function") {
      return await window.pywebview.api[methodName](...args);
    } else {
      console.warn(`[Mock API] call ${methodName}`, args);
      return { success: false, error: "PyWebView API가 아직 준비되지 않았습니다." };
    }
  } catch (err) {
    console.error(`API Call error [${methodName}]:`, err);
    return { success: false, error: err.toString() };
  }
};

// UI Initializer
const initApp = async () => {
  setupTabs();
  setupFilterEvents();
  setupModalEvents();
  setupActionButtons();
  setupChatbot();

  // Load Main Data
  const res = await callApi("get_init_data");
  if (res && res.success) {
    applyData(res.data);
  }

  // Load FAQ Knowledge Data
  const faqRes = await callApi("get_faq_data");
  if (faqRes && faqRes.success) {
    state.faqData = faqRes.data || state.faqData;
    state.faqLogs = faqRes.logs || [];
  }

  initWelcomeChatMessage();
  showToast("e호조 지출안내 AI 챗봇 및 대시보드가 준비되었습니다.", "success");
};

const applyData = (data) => {
  state.records = data.records || [];
  state.statistics = data.statistics || null;
  state.codes = data.codes || state.codes;
  state.backups = data.backups || [];
  state.file_info = data.file_info || null;

  populateCodeDropdowns();
  renderDashboard();
  renderLedgerTable();
  renderAnalytics();
  renderSyncInfo();
};

// Setup Navigation Tabs
const setupTabs = () => {
  const tabs = document.querySelectorAll(".nav-tab-btn");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");

      const targetId = tab.getAttribute("data-target");
      document.querySelectorAll(".tab-pane").forEach((pane) => {
        pane.classList.remove("active");
      });
      const targetPane = document.getElementById(targetId);
      if (targetPane) targetPane.classList.add("active");

      if (targetId === "tab-dashboard") {
        setTimeout(resizeCharts, 50);
      } else if (targetId === "tab-faq") {
        setTimeout(scrollChatToBottom, 50);
        document.getElementById("chatInputField")?.focus();
      }
    });
  });
};

// Populate Select Dropdowns
const populateCodeDropdowns = () => {
  const deptHtml = state.codes.departments.map((d) => `<option value="${d.name}">${d.name} (${d.code})</option>`).join("");
  document.getElementById("filterDept").innerHTML = `<option value="">모든 부서</option>` + deptHtml;
  document.getElementById("formDept").innerHTML = `<option value="">부서 선택</option>` + deptHtml;

  const accHtml = state.codes.accounts.map((a) => `<option value="${a.name}">${a.name} (${a.code})</option>`).join("");
  document.getElementById("filterAccount").innerHTML = `<option value="">모든 계정과목</option>` + accHtml;
  document.getElementById("formAccount").innerHTML = `<option value="">계정과목 선택</option>` + accHtml;

  const paySelect = document.getElementById("formPayMethod");
  const payHtml = state.codes.payment_methods.map((p) => `<option value="${p.name}">${p.name}</option>`).join("");
  paySelect.innerHTML = `<option value="">결제수단 선택</option>` + payHtml;

  const proofSelect = document.getElementById("formProof");
  const proofHtml = state.codes.proof_types.map((pr) => `<option value="${pr.name}">${pr.name}</option>`).join("");
  proofSelect.innerHTML = `<option value="">증빙구분 선택</option>` + proofHtml;
};

// Render Dashboard KPI and Charts
const renderDashboard = () => {
  if (!state.statistics) return;
  const s = state.statistics.summary;

  document.getElementById("kpiTotalCount").textContent = `${formatNumber(s.total_count)}건`;
  document.getElementById("kpiTotalCountSub").textContent = `승인 ${s.approved_count}건 / 대기 ${s.pending_count}건 / 반려 ${s.rejected_count}건`;

  document.getElementById("kpiTotalAmount").textContent = formatCurrency(s.total_amount);
  document.getElementById("kpiApprovedAmount").textContent = formatCurrency(s.approved_amount);
  
  const appRate = s.total_amount > 0 ? ((s.approved_amount / s.total_amount) * 100).toFixed(1) : 0;
  document.getElementById("kpiApprovedRate").textContent = `전체 집행액의 ${appRate}% 승인 완료`;

  document.getElementById("kpiPendingAmount").textContent = formatCurrency(s.pending_amount);
  document.getElementById("kpiPendingRate").textContent = `대기 ${s.pending_count}건 (${formatCurrency(s.pending_amount)})`;

  renderMonthlyChart();
  renderDeptChart();
  renderAccountChart();
  renderPaymentChart();
};

const resizeCharts = () => {
  Object.values(state.charts).forEach((chart) => {
    if (chart) chart.resize();
  });
};

const renderMonthlyChart = () => {
  const ctx = document.getElementById("monthlyChart");
  if (!ctx) return;

  const monthly = state.statistics.monthly || [];
  const labels = monthly.map((m) => m.month);
  const totalAmts = monthly.map((m) => m.total);
  const appAmts = monthly.map((m) => m.approved);
  const counts = monthly.map((m) => m.count);

  if (state.charts.monthly) state.charts.monthly.destroy();

  state.charts.monthly = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "총 합계금액",
          data: totalAmts,
          backgroundColor: "rgba(37, 99, 235, 0.7)",
          borderColor: "#2563eb",
          borderWidth: 1,
          borderRadius: 4,
          order: 2
        },
        {
          label: "승인완료액",
          data: appAmts,
          backgroundColor: "rgba(16, 185, 129, 0.75)",
          borderColor: "#10b981",
          borderWidth: 1,
          borderRadius: 4,
          order: 3
        },
        {
          label: "지출건수 (건)",
          data: counts,
          type: "line",
          borderColor: "#f59e0b",
          backgroundColor: "#f59e0b",
          borderWidth: 2.5,
          pointRadius: 4,
          pointHoverRadius: 6,
          yAxisID: "yCount",
          order: 1
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { position: "top", labels: { font: { size: 12, family: "Pretendard" } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              if (ctx.dataset.yAxisID === "yCount") return ` 지출건수: ${ctx.raw}건`;
              return ` ${ctx.dataset.label}: ${formatCurrency(ctx.raw)}`;
            }
          }
        }
      },
      scales: {
        x: { grid: { display: false } },
        y: {
          type: "linear",
          position: "left",
          ticks: {
            callback: (v) => v >= 1000000 ? `${(v / 1000000).toFixed(0)}백만원` : `${(v / 1000).toFixed(0)}천원`
          }
        },
        yCount: {
          type: "linear",
          position: "right",
          grid: { drawOnChartArea: false },
          ticks: { stepSize: 5, callback: (v) => `${v}건` }
        }
      }
    }
  });
};

const renderDeptChart = () => {
  const ctx = document.getElementById("deptChart");
  if (!ctx) return;

  const depts = state.statistics.departments || [];
  const labels = depts.map((d) => d.name);
  const data = depts.map((d) => d.amount);
  const colors = ["#2563eb", "#3b82f6", "#60a5fa", "#10b981", "#34d399", "#8b5cf6", "#f59e0b", "#ec4899", "#14b8a6"];

  if (state.charts.dept) state.charts.dept.destroy();

  state.charts.dept = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [
        {
          data: data,
          backgroundColor: colors.slice(0, labels.length),
          borderWidth: 2,
          borderColor: "#ffffff"
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
              const pct = total > 0 ? ((ctx.raw / total) * 100).toFixed(1) : 0;
              return ` ${ctx.label}: ${formatCurrency(ctx.raw)} (${pct}%)`;
            }
          }
        }
      },
      cutout: "60%"
    }
  });
};

const renderAccountChart = () => {
  const ctx = document.getElementById("accountChart");
  if (!ctx) return;

  const accounts = (state.statistics.accounts || []).slice(0, 8);
  const labels = accounts.map((a) => a.name);
  const data = accounts.map((a) => a.amount);

  if (state.charts.account) state.charts.account.destroy();

  state.charts.account = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "지출금액",
          data: data,
          backgroundColor: "#8b5cf6",
          borderRadius: 4
        }
      ]
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ` 집행금액: ${formatCurrency(ctx.raw)}`
          }
        }
      },
      scales: {
        x: {
          ticks: {
            callback: (v) => v >= 1000000 ? `${(v / 1000000).toFixed(0)}M` : `${v}`
          }
        },
        y: { grid: { display: false } }
      }
    }
  });
};

const renderPaymentChart = () => {
  const ctx = document.getElementById("paymentChart");
  if (!ctx) return;

  const pmList = state.statistics.payment_methods || [];
  const labels = pmList.map((p) => p.name);
  const data = pmList.map((p) => p.amount);
  const colors = ["#0ea5e9", "#0284c7", "#38bdf8", "#7dd3fc", "#bae6fd"];

  if (state.charts.payment) state.charts.payment.destroy();

  state.charts.payment = new Chart(ctx, {
    type: "pie",
    data: {
      labels: labels,
      datasets: [
        {
          data: data,
          backgroundColor: colors.slice(0, labels.length),
          borderWidth: 2,
          borderColor: "#ffffff"
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
              const pct = total > 0 ? ((ctx.raw / total) * 100).toFixed(1) : 0;
              return ` ${ctx.label}: ${formatCurrency(ctx.raw)} (${pct}%)`;
            }
          }
        }
      }
    }
  });
};

// Filter & Sort Ledger Table
const getFilteredRecords = () => {
  const search = document.getElementById("filterSearch").value.toLowerCase().trim();
  const month = document.getElementById("filterMonth").value;
  const dept = document.getElementById("filterDept").value;
  const acc = document.getElementById("filterAccount").value;
  const status = document.getElementById("filterStatus").value;

  return state.records.filter((r) => {
    if (search) {
      const matchSearch =
        (r.id && r.id.toLowerCase().includes(search)) ||
        (r.requester && r.requester.toLowerCase().includes(search)) ||
        (r.description && r.description.toLowerCase().includes(search)) ||
        (r.account_subject && r.account_subject.toLowerCase().includes(search)) ||
        (r.remarks && r.remarks.toLowerCase().includes(search));
      if (!matchSearch) return false;
    }

    if (month && r.expense_date) {
      const mStr = r.expense_date.split("-")[1];
      if (mStr !== month) return false;
    }

    if (dept && r.department !== dept) return false;
    if (acc && r.account_subject !== acc) return false;
    if (status && r.status !== status) return false;

    return true;
  });
};

const renderLedgerTable = () => {
  const tbody = document.getElementById("ledgerTableBody");
  const filtered = getFilteredRecords();

  filtered.sort((a, b) => {
    let valA = a[state.sortCol] ?? "";
    let valB = b[state.sortCol] ?? "";

    if (typeof valA === "number" && typeof valB === "number") {
      return state.sortAsc ? valA - valB : valB - valA;
    }
    return state.sortAsc
      ? String(valA).localeCompare(String(valB), "ko")
      : String(valB).localeCompare(String(valA), "ko");
  });

  tbody.innerHTML = "";
  let selectedSum = 0;

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="14" class="cell-center" style="padding: 30px; color: var(--text-muted);">조건에 맞는 결의 데이터가 없습니다.</td></tr>`;
  } else {
    filtered.forEach((r) => {
      const tr = document.createElement("tr");
      const isChecked = state.selectedIds.has(r.id);
      if (isChecked) {
        tr.classList.add("selected");
        selectedSum += r.total_amount;
      }

      let badgeClass = "badge-pending";
      if (r.status === "승인완료") badgeClass = "badge-approved";
      if (r.status === "반려") badgeClass = "badge-rejected";

      tr.innerHTML = `
        <td class="cell-center">
          <input type="checkbox" class="row-checkbox" data-id="${r.id}" ${isChecked ? "checked" : ""}>
        </td>
        <td><strong>${r.id}</strong></td>
        <td>${r.expense_date || "-"}</td>
        <td>${r.department || "-"}</td>
        <td>${r.requester || "-"} <span style="color:var(--text-muted);font-size:11px;">(${r.position || "사원"})</span></td>
        <td><span class="badge" style="background:#f1f5f9;color:#334155;">${r.account_subject || "-"}</span></td>
        <td style="max-width:240px;overflow:hidden;text-overflow:ellipsis;" title="${r.description || ""}">${r.description || "-"}</td>
        <td class="cell-num">${formatNumber(r.supply_amount)}</td>
        <td class="cell-num">${formatNumber(r.vat_amount)}</td>
        <td class="cell-num" style="color:var(--primary-text);">${formatNumber(r.total_amount)}</td>
        <td><span style="font-size:11.5px;color:var(--text-muted);">${r.payment_method || "-"}</span></td>
        <td class="cell-center"><span class="badge ${badgeClass}">${r.status}</span></td>
        <td>${r.scheduled_pay_date || "-"}</td>
        <td class="cell-center">
          <div style="display:flex;gap:4px;justify-content:center;">
            <button class="btn btn-secondary btn-sm btn-icon btn-edit-row" data-id="${r.id}" title="수정">✏️</button>
            <button class="btn btn-secondary btn-sm btn-icon btn-del-row" data-id="${r.id}" title="삭제" style="color:var(--danger);">🗑️</button>
          </div>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  document.getElementById("tableCountInfo").textContent = `총 ${state.records.length}건 중 ${filtered.length}건 표시 (선택: ${state.selectedIds.size}건)`;
  document.getElementById("tableSumInfo").textContent = `선택 금액 합계: ${formatCurrency(selectedSum)}`;

  setupTableRowEvents();
};

const setupTableRowEvents = () => {
  document.querySelectorAll(".row-checkbox").forEach((chk) => {
    chk.addEventListener("change", (e) => {
      const id = e.target.getAttribute("data-id");
      if (e.target.checked) state.selectedIds.add(id);
      else state.selectedIds.delete(id);
      renderLedgerTable();
    });
  });

  document.querySelectorAll(".btn-edit-row").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-id");
      openEditModal(id);
    });
  });

  document.querySelectorAll(".btn-del-row").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-id");
      confirmDeleteRecords([id]);
    });
  });
};

// Filter Toolbar Events
const setupFilterEvents = () => {
  const triggerFilter = () => renderLedgerTable();

  document.getElementById("filterSearch").addEventListener("input", triggerFilter);
  document.getElementById("filterMonth").addEventListener("change", triggerFilter);
  document.getElementById("filterDept").addEventListener("change", triggerFilter);
  document.getElementById("filterAccount").addEventListener("change", triggerFilter);
  document.getElementById("filterStatus").addEventListener("change", triggerFilter);

  document.getElementById("btnResetFilter").addEventListener("click", () => {
    document.getElementById("filterSearch").value = "";
    document.getElementById("filterMonth").value = "";
    document.getElementById("filterDept").value = "";
    document.getElementById("filterAccount").value = "";
    document.getElementById("filterStatus").value = "";
    renderLedgerTable();
  });

  document.querySelectorAll("#ledgerTable th[data-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.getAttribute("data-sort");
      if (state.sortCol === col) {
        state.sortAsc = !state.sortAsc;
      } else {
        state.sortCol = col;
        state.sortAsc = true;
      }
      renderLedgerTable();
    });
  });

  document.getElementById("checkAll").addEventListener("change", (e) => {
    const filtered = getFilteredRecords();
    if (e.target.checked) {
      filtered.forEach((r) => state.selectedIds.add(r.id));
    } else {
      state.selectedIds.clear();
    }
    renderLedgerTable();
  });
};

// Actions (Create, Edit, Delete, Batch, Sync)
const setupActionButtons = () => {
  document.getElementById("btnNewRecord").addEventListener("click", openNewModal);

  document.getElementById("btnBatchApprove").addEventListener("click", () => {
    if (state.selectedIds.size === 0) return showToast("선택된 항목이 없습니다.", "info");
    batchUpdateStatus([...state.selectedIds], "승인완료");
  });

  document.getElementById("btnBatchDelete").addEventListener("click", () => {
    if (state.selectedIds.size === 0) return showToast("선택된 항목이 없습니다.", "info");
    confirmDeleteRecords([...state.selectedIds]);
  });

  document.getElementById("btnExportCsv").addEventListener("click", exportToCsv);

  document.getElementById("btnReload").addEventListener("click", reloadData);
  document.getElementById("btnOpenExcel").addEventListener("click", openExcelFile);
  document.getElementById("btnOpenExcel2").addEventListener("click", openExcelFile);
  document.getElementById("btnOpenFolder").addEventListener("click", openFolder);
  document.getElementById("btnShortcut").addEventListener("click", createShortcut);
  document.getElementById("btnShortcut2").addEventListener("click", createShortcut);
};

const reloadData = async () => {
  showToast("엑셀 파일에서 데이터를 새로고침하는 중...", "info");
  const res = await callApi("reload_from_excel");
  if (res && res.success) {
    applyData(res.data);
    showToast(res.message, "success");
  } else {
    showToast("새로고침 실패: " + (res?.error || "오류"), "error");
  }
};

const openExcelFile = async () => {
  const res = await callApi("open_excel_file");
  if (res && res.success) showToast(res.message, "success");
  else showToast("엑셀 열기 실패: " + (res?.error || "오류"), "error");
};

const openFolder = async () => {
  const res = await callApi("open_excel_folder");
  if (res && res.success) showToast(res.message, "success");
  else showToast("폴더 열기 실패: " + (res?.error || "오류"), "error");
};

const createShortcut = async () => {
  const res = await callApi("create_desktop_shortcut");
  if (res && res.success) showToast(res.message, "success");
  else showToast("바로가기 생성 실패: " + (res?.error || "오류"), "error");
};

const batchUpdateStatus = async (ids, status) => {
  showToast(`${ids.length}건 상태 변경 중...`, "info");
  const res = await callApi("batch_update_status", ids, status);
  if (res && res.success) {
    applyData(res.data);
    state.selectedIds.clear();
    showToast(res.message, "success");
  } else {
    showToast("상태 변경 실패: " + (res?.error || "오류"), "error");
  }
};

const confirmDeleteRecords = async (ids) => {
  const confirmed = confirm(`선택하신 ${ids.length}건의 지출결의 내역을 정말 삭제하시겠습니까?\n(엑셀 파일에 즉시 반영되며 자동 백업본이 생성됩니다.)`);
  if (!confirmed) return;

  showToast(`${ids.length}건 삭제 중...`, "info");
  const res = await callApi("delete_records", ids);
  if (res && res.success) {
    ids.forEach((id) => state.selectedIds.delete(id));
    applyData(res.data);
    showToast(res.message, "success");
  } else {
    showToast("삭제 실패: " + (res?.error || "오류"), "error");
  }
};

// Modal Operations
const setupModalEvents = () => {
  const modal = document.getElementById("recordModal");
  document.getElementById("btnModalClose").addEventListener("click", () => modal.classList.remove("active"));
  document.getElementById("btnModalCancel").addEventListener("click", () => modal.classList.remove("active"));

  const supplyInput = document.getElementById("formSupply");
  const vatInput = document.getElementById("formVat");
  const totalInput = document.getElementById("formTotal");

  supplyInput.addEventListener("input", () => {
    const supply = parseInt(supplyInput.value) || 0;
    vatInput.value = Math.round(supply * 0.1);
    totalInput.value = supply + Math.round(supply * 0.1);
  });

  vatInput.addEventListener("input", () => {
    const supply = parseInt(supplyInput.value) || 0;
    const vat = parseInt(vatInput.value) || 0;
    totalInput.value = supply + vat;
  });

  document.getElementById("recordForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    const recordData = {
      id: document.getElementById("formId").value,
      status: document.getElementById("formStatus").value,
      expense_date: document.getElementById("formExpenseDate").value,
      account_date: document.getElementById("formAccountDate").value,
      department: document.getElementById("formDept").value,
      requester: document.getElementById("formRequester").value,
      position: document.getElementById("formPosition").value,
      account_subject: document.getElementById("formAccount").value,
      description: document.getElementById("formDesc").value,
      supply_amount: parseInt(document.getElementById("formSupply").value) || 0,
      vat_amount: parseInt(document.getElementById("formVat").value) || 0,
      payment_method: document.getElementById("formPayMethod").value,
      proof_type: document.getElementById("formProof").value,
      scheduled_pay_date: document.getElementById("formScheduledDate").value,
      remarks: document.getElementById("formRemarks").value
    };

    showToast("엑셀 파일에 저장 및 수식 갱신 중...", "info");
    const res = await callApi("save_record", recordData);
    if (res && res.success) {
      modal.classList.remove("active");
      applyData(res.data);
      showToast(res.message, "success");
    } else {
      showToast("저장 실패: " + (res?.error || "오류 발생"), "error");
    }
  });
};

const openNewModal = async () => {
  document.getElementById("modalTitle").textContent = "신규 지출결의서 등록";
  const form = document.getElementById("recordForm");
  form.reset();

  const today = new Date().toISOString().split("T")[0];
  document.getElementById("formExpenseDate").value = today;
  document.getElementById("formAccountDate").value = today;
  document.getElementById("formStatus").value = "결재대기";

  const nextIdRes = await callApi("get_next_id");
  document.getElementById("formId").value = nextIdRes?.next_id || "";

  document.getElementById("recordModal").classList.add("active");
};

const openEditModal = (id) => {
  const record = state.records.find((r) => r.id === id);
  if (!record) return;

  document.getElementById("modalTitle").textContent = `지출결의서 수정 [${record.id}]`;
  document.getElementById("formId").value = record.id;
  document.getElementById("formStatus").value = record.status || "결재대기";
  document.getElementById("formExpenseDate").value = record.expense_date || "";
  document.getElementById("formAccountDate").value = record.account_date || "";
  document.getElementById("formDept").value = record.department || "";
  document.getElementById("formRequester").value = record.requester || "";
  document.getElementById("formPosition").value = record.position || "";
  document.getElementById("formAccount").value = record.account_subject || "";
  document.getElementById("formDesc").value = record.description || "";
  document.getElementById("formSupply").value = record.supply_amount || 0;
  document.getElementById("formVat").value = record.vat_amount || 0;
  document.getElementById("formTotal").value = record.total_amount || 0;
  document.getElementById("formPayMethod").value = record.payment_method || "";
  document.getElementById("formProof").value = record.proof_type || "";
  document.getElementById("formScheduledDate").value = record.scheduled_pay_date || "";
  document.getElementById("formRemarks").value = record.remarks || "";

  document.getElementById("recordModal").classList.add("active");
};

// Analytics Tab
const renderAnalytics = () => {
  if (!state.statistics) return;

  const deptContainer = document.getElementById("deptAnalyticsList");
  deptContainer.innerHTML = state.statistics.departments
    .map((d, i) => `
      <div class="dept-rank-item">
        <div class="dept-rank-left">
          <span class="dept-badge-rank">${i + 1}</span>
          <div>
            <strong>${d.name}</strong>
            <div style="font-size:11px;color:var(--text-muted);">${d.count}건 (승인 ${formatCurrency(d.approved)})</div>
          </div>
        </div>
        <div style="text-align:right;">
          <div class="dept-rank-amount">${formatCurrency(d.amount)}</div>
          <div style="font-size:11px;color:var(--primary);font-weight:600;">${d.percentage}%</div>
        </div>
      </div>
    `)
    .join("");

  const accContainer = document.getElementById("accountAnalyticsList");
  accContainer.innerHTML = state.statistics.accounts
    .map((a, i) => `
      <div class="dept-rank-item">
        <div class="dept-rank-left">
          <span class="dept-badge-rank" style="background:#f3e8ff;color:#7e22ce;">${i + 1}</span>
          <div>
            <strong>${a.name}</strong>
            <div style="font-size:11px;color:var(--text-muted);">${a.count}건 집행</div>
          </div>
        </div>
        <div style="text-align:right;">
          <div class="dept-rank-amount">${formatCurrency(a.amount)}</div>
          <div style="font-size:11px;color:#7e22ce;font-weight:600;">${a.percentage}%</div>
        </div>
      </div>
    `)
    .join("");
};

// Sync & Backup Tab
const renderSyncInfo = () => {
  if (!state.file_info) return;

  document.getElementById("syncFileName").textContent = state.file_info.name;
  document.getElementById("syncFilePath").textContent = state.file_info.path;
  document.getElementById("syncFileModified").textContent = state.file_info.last_modified;

  const lockedBadge = document.getElementById("syncFileLocked");
  const dot = document.getElementById("statusDot");
  const text = document.getElementById("syncStatusText");

  if (state.file_info.is_locked) {
    lockedBadge.className = "badge badge-rejected";
    lockedBadge.textContent = "엑셀 프로그램에서 열려 있음 (잠김)";
    dot.style.background = "#ef4444";
    text.textContent = "파일 잠김 (Excel 열림)";
  } else {
    lockedBadge.className = "badge badge-approved";
    lockedBadge.textContent = "정상 (실시간 양방향 연동 중)";
    dot.style.background = "#10b981";
    text.textContent = "동기화 완료";
  }

  const tbody = document.getElementById("backupTableBody");
  if (!state.backups || state.backups.length === 0) {
    tbody.innerHTML = `<tr><td colspan="3" class="cell-center" style="padding:15px;color:var(--text-muted);">백업 내역이 없습니다.</td></tr>`;
  } else {
    tbody.innerHTML = state.backups
      .map((b) => `
        <tr>
          <td><span style="font-family:monospace;font-size:11px;">${b.filename}</span></td>
          <td>${b.created_at}</td>
          <td class="cell-center">
            <button class="btn btn-secondary btn-sm btn-restore-backup" data-file="${b.filename}">복원</button>
          </td>
        </tr>
      `)
      .join("");

    document.querySelectorAll(".btn-restore-backup").forEach((btn) => {
      btn.addEventListener("click", () => {
        const file = btn.getAttribute("data-file");
        confirmRestoreBackup(file);
      });
    });
  }
};

const confirmRestoreBackup = async (filename) => {
  const confirmed = confirm(`정말 [${filename}] 백업 시점으로 엑셀 데이터를 복원하시겠습니까?\n(현재 상태는 새로운 백업으로 자동 보관됩니다.)`);
  if (!confirmed) return;

  showToast("백업 복원 중...", "info");
  const res = await callApi("restore_backup", filename);
  if (res && res.success) {
    applyData(res.data);
    showToast(res.message, "success");
  } else {
    showToast("복원 실패: " + (res?.error || "오류"), "error");
  }
};

// CSV Export
const exportToCsv = () => {
  const filtered = getFilteredRecords();
  if (filtered.length === 0) return showToast("내보낼 데이터가 없습니다.", "info");

  const headers = ["결의번호", "지출일자", "회계일자", "신청부서", "신청자", "직급", "계정과목", "적요", "공급가액", "부가세", "합계금액", "결제수단", "증빙구분", "결재상태", "지급예정일", "비고"];
  const rows = filtered.map((r) => [
    r.id, r.expense_date, r.account_date, r.department, r.requester, r.position, r.account_subject,
    `"${(r.description || "").replace(/"/g, '""')}"`,
    r.supply_amount, r.vat_amount, r.total_amount, r.payment_method, r.proof_type, r.status, r.scheduled_pay_date,
    `"${(r.remarks || "").replace(/"/g, '""')}"`
  ]);

  const csvContent = "\uFEFF" + [headers.join(","), ...rows.map((e) => e.join(","))].join("\n");
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `지출원장_${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
  showToast("CSV 파일이 성공적으로 다운로드되었습니다.", "success");
};

// =========================================
// e호조 지출안내 AI 챗봇 (Chatbot Engine)
// =========================================

const scrollChatToBottom = () => {
  const container = document.getElementById("chatMessagesFeed");
  if (container) {
    container.scrollTop = container.scrollHeight;
  }
};

const initWelcomeChatMessage = () => {
  const container = document.getElementById("chatMessagesFeed");
  container.innerHTML = "";

  appendBotMessage({
    type: "welcome",
    text: `안녕하세요! 🏛️ <strong>e호조 지방재정 지출안내 AI 도우미 봇</strong>입니다.<br>
           어려운 회계 규정이나 복잡한 e호조 메뉴를 일일이 찾지 마시고, <strong>아래 상황별 버튼을 누르시거나</strong> 평소 쓰시는 말로 질문해 보세요!`,
    chips: [
      { label: "💡 3초 내 상황 진단 마법사", action: "start_wizard" },
      { label: "📑 홈택스 세금계산서 미조회", query: "홈택스 세금계산서가 안 보여요" },
      { label: "💳 법인카드 승인내역 미조회", query: "카드 결제했는데 승인내역이 안 떠요" },
      { label: "🔄 원인행위 결재 후 취소/변경", query: "원인행위 결재 끝났는데 취소하고 싶어요" },
      { label: "🏦 거래처 계좌 실명오류", query: "채권자 계좌 실명조회 실패" },
      { label: "↩️ 지출결의 반려 요청", query: "결재 완료된 지출결의서 수정하고 싶어요" },
      { label: "💰 예산 잔액 부족 오류", query: "예산잔액 초과로 저장이 안 돼요" },
      { label: "🔑 e호조 권한 신청", query: "e호조 권한 신청 어디서 하나요?" }
    ]
  });
};

const appendUserMessage = (text) => {
  const container = document.getElementById("chatMessagesFeed");
  const row = document.createElement("div");
  row.className = "chat-message-row user";
  row.innerHTML = `
    <div class="chat-message-content">
      <div class="chat-bubble">${escapeHtml(text)}</div>
      <div class="chat-time">${getCurrentTimeStr()}</div>
    </div>
  `;
  container.appendChild(row);
  scrollChatToBottom();
};

const showTypingIndicator = () => {
  const container = document.getElementById("chatMessagesFeed");
  const typingRow = document.createElement("div");
  typingRow.className = "chat-message-row bot typing-row";
  typingRow.id = "typingIndicator";
  typingRow.innerHTML = `
    <div class="chat-avatar-mini">🤖</div>
    <div class="chat-message-content">
      <div class="typing-indicator">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    </div>
  `;
  container.appendChild(typingRow);
  scrollChatToBottom();
};

const hideTypingIndicator = () => {
  const indicator = document.getElementById("typingIndicator");
  if (indicator) indicator.remove();
};

const appendBotMessage = ({ type, text, card, chips, feedback = true }) => {
  hideTypingIndicator();
  const container = document.getElementById("chatMessagesFeed");
  const row = document.createElement("div");
  row.className = "chat-message-row bot";

  let cardHtml = "";
  if (card) {
    cardHtml = `
      <div class="bot-rich-card">
        <div class="bot-card-title">🏛️ ${card.title}</div>
        <div style="font-weight:600;color:#047857;margin-bottom:6px;">💡 ${card.summary}</div>
        <div class="bot-steps-list">
          ${(card.steps || []).map((s) => `<div class="bot-step-line">${s}</div>`).join("")}
        </div>
        ${card.caution ? `<div class="bot-caution-box">⚠️ <strong>주의사항:</strong> ${card.caution}</div>` : ""}
      </div>
    `;
  }

  let chipsHtml = "";
  if (chips && chips.length > 0) {
    chipsHtml = `
      <div class="chat-action-chips">
        ${chips.map((c) => `<button class="chat-chip-btn" data-action="${c.action || ''}" data-query="${c.query || ''}">${c.label}</button>`).join("")}
      </div>
    `;
  }

  let feedbackHtml = "";
  if (feedback && type !== "welcome") {
    feedbackHtml = `
      <div style="display:flex;align-items:center;gap:6px;font-size:11px;color:var(--text-muted);margin-top:6px;">
        <span>답변이 도움이 되었나요?</span>
        <button class="btn btn-secondary btn-sm" style="padding:2px 8px;font-size:11px;" onclick="showToast('소중한 피드백 감사합니다! 👍', 'success')">👍 유용해요</button>
        <button class="btn btn-secondary btn-sm" style="padding:2px 8px;font-size:11px;" onclick="document.getElementById('btnOpenQuestionModal').click()">👎 다른 질문 남기기</button>
      </div>
    `;
  }

  row.innerHTML = `
    <div class="chat-avatar-mini">🤖</div>
    <div class="chat-message-content">
      <div class="chat-bubble">
        <div>${text}</div>
        ${cardHtml}
        ${chipsHtml}
        ${feedbackHtml}
      </div>
      <div class="chat-time">${getCurrentTimeStr()}</div>
    </div>
  `;

  container.appendChild(row);
  scrollChatToBottom();

  // Attach chip events
  row.querySelectorAll(".chat-chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      const action = chip.getAttribute("data-action");
      const query = chip.getAttribute("data-query");
      if (action === "start_wizard") {
        handleDiagnosticWizardStart();
      } else if (action === "open_question_modal") {
        document.getElementById("btnOpenQuestionModal").click();
      } else if (query) {
        handleUserChatMessage(query);
      }
    });
  });
};

const handleUserChatMessage = async (userQuery) => {
  userQuery = (userQuery || "").trim();
  if (!userQuery) return;

  appendUserMessage(userQuery);
  showTypingIndicator();

  // 1. Check if user wants diagnosis wizard
  if (userQuery.includes("진단") || userQuery.includes("마법사") || userQuery.includes("어디") || userQuery.includes("도와줘")) {
    setTimeout(() => {
      handleDiagnosticWizardStart();
    }, 400);
    return;
  }

  // 2. Search knowledge base
  const res = await callApi("search_faq", userQuery);
  setTimeout(() => {
    if (res && res.success && res.results && res.results.length > 0) {
      const bestFaq = res.results[0];
      const otherMatches = res.results.slice(1, 4).map((f) => ({
        label: f.title,
        query: f.title
      }));

      appendBotMessage({
        type: "answer",
        text: `질문하신 e호조 업무에 대한 해결 가이드입니다:`,
        card: bestFaq,
        chips: otherMatches.length > 0 ? otherMatches : [
          { label: "💡 3초 진단 마법사 해보기", action: "start_wizard" },
          { label: "💬 e호조 관리자에게 질문하기", action: "open_question_modal" }
        ]
      });
    } else {
      // Fallback response
      appendBotMessage({
        type: "fallback",
        text: `죄송합니다. <strong>'${escapeHtml(userQuery)}'</strong>에 대한 정확한 e호조 매뉴얼을 찾지 못했어요. 😢<br>
               아래 추천 항목을 확인하시거나, 관리자에게 질문을 남겨주시면 가이드에 반영하겠습니다!`,
        chips: [
          { label: "💬 관리자에게 질문 직접 전달하기", action: "open_question_modal" },
          { label: "💡 3초 내 상황 진단 마법사", action: "start_wizard" },
          { label: "📑 세금계산서 미조회", query: "홈택스 세금계산서 조회" },
          { label: "💳 법인카드 미조회", query: "카드 승인내역 조회" },
          { label: "🔄 원인행위 취소/변경", query: "원인행위 취소" }
        ]
      });
    }
  }, 350);
};

const handleDiagnosticWizardStart = () => {
  const wizards = state.faqData.wizards || [];
  appendBotMessage({
    type: "wizard",
    text: `💡 <strong>3초 역추적 진단기</strong><br>
           어려운 행정 용어 대신, <strong>지금 모니터 화면에 보이는 상태</strong>를 선택해 주세요:`,
    chips: wizards.map((w) => ({
      label: w.label,
      action: "wizard_select_" + w.id
    })),
    feedback: false
  });

  // Attach wizard specific action handlers
  setTimeout(() => {
    document.querySelectorAll(".chat-chip-btn[data-action^='wizard_select_']").forEach((btn) => {
      btn.addEventListener("click", () => {
        const action = btn.getAttribute("data-action");
        const wid = action.replace("wizard_select_", "");
        const wizardItem = wizards.find((w) => w.id === wid);
        if (wizardItem) {
          appendUserMessage(wizardItem.label);
          showTypingIndicator();
          setTimeout(() => {
            appendBotMessage({
              type: "wizard_result",
              text: `선택하신 <strong>[${wizardItem.state_badge}]</strong>에 대한 즉시 해결 조치법입니다:`,
              card: {
                title: wizardItem.state_badge + " 즉시 조치 가이드",
                summary: "현재 상태에서 즉시 실행할 수 있는 방법입니다.",
                steps: [wizardItem.guide],
                caution: "추가 문의사항이 있으시면 회계과 지출계로 문의해 주세요."
              },
              chips: [
                { label: "💡 다른 상태 진단하기", action: "start_wizard" },
                { label: "📑 세금계산서 미조회", query: "홈택스 세금계산서" },
                { label: "↩️ 지출결의 반려 요청", query: "지출결의서 수정" },
                { label: "💬 관리자에게 질문하기", action: "open_question_modal" }
              ]
            });
          }, 300);
        }
      });
    });
  }, 100);
};

const setupChatbot = () => {
  const inputField = document.getElementById("chatInputField");
  const sendBtn = document.getElementById("btnSendChat");
  const resetBtn = document.getElementById("btnResetChat");

  const sendMsg = () => {
    const text = inputField.value;
    if (text.trim()) {
      inputField.value = "";
      handleUserChatMessage(text);
    }
  };

  sendBtn.addEventListener("click", sendMsg);
  inputField.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMsg();
    }
  });

  resetBtn.addEventListener("click", () => {
    initWelcomeChatMessage();
    showToast("대화 내용이 초기화되었습니다.", "info");
  });

  // Quick prompt buttons at the bottom
  document.querySelectorAll(".quick-prompt-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const msg = btn.getAttribute("data-msg");
      handleUserChatMessage(msg);
    });
  });

  // Question Submission Modal
  const qModal = document.getElementById("questionModal");
  document.getElementById("btnQuestionClose").addEventListener("click", () => qModal.classList.remove("active"));
  document.getElementById("btnQuestionCancel").addEventListener("click", () => qModal.classList.remove("active"));

  document.getElementById("questionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const qData = {
      category: document.getElementById("qCategory").value,
      is_money_out: document.getElementById("qMoneyOut").value,
      requester: document.getElementById("qRequester").value,
      question: document.getElementById("qContent").value
    };

    showToast("질문을 제출하는 중...", "info");
    const res = await callApi("submit_unresolved_question", qData);
    if (res && res.success) {
      qModal.classList.remove("active");
      showToast("질문이 성공적으로 등록되었습니다!\n관리자가 검토 후 답변 가이드에 반영합니다.", "success");
      appendBotMessage({
        type: "submitted",
        text: `✅ <strong>질문이 정상적으로 접수되었습니다!</strong><br>
               접수된 내용: <em>"${escapeHtml(qData.question)}"</em><br>
               관리자가 검토 후 e호조 지식베이스에 최신 가이드를 업데이트할 예정입니다. 감사합니다!`
      });
    } else {
      showToast("질문 등록 실패: " + (res?.error || "오류"), "error");
    }
  });

  // Admin New FAQ Modal
  const faqModal = document.getElementById("faqModal");
  document.getElementById("btnNewFaq").addEventListener("click", openNewFaqModal);
  document.getElementById("btnFaqModalClose").addEventListener("click", () => faqModal.classList.remove("active"));
  document.getElementById("btnFaqModalCancel").addEventListener("click", () => faqModal.classList.remove("active"));

  document.getElementById("faqForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const rawSteps = document.getElementById("faqFormSteps").value.split("\n").filter((s) => s.trim().length > 0);
    const rawTags = document.getElementById("faqFormTags").value.split(",").map((t) => t.trim()).filter((t) => t.length > 0);

    const faqData = {
      id: document.getElementById("faqFormId").value,
      title: document.getElementById("faqFormTitle").value,
      stage: document.getElementById("faqFormStage").value,
      category: document.getElementById("faqFormCategory").value,
      tags: rawTags,
      summary: document.getElementById("faqFormSummary").value,
      steps: rawSteps,
      caution: document.getElementById("faqFormCaution").value
    };

    showToast("가이드 저장 중...", "info");
    const res = await callApi("save_faq_item", faqData);
    if (res && res.success) {
      faqModal.classList.remove("active");
      state.faqData = res.data;
      showToast(res.message, "success");
      appendBotMessage({
        type: "admin_update",
        text: `🎉 새 e호조 가이드 <strong>[${escapeHtml(faqData.title)}]</strong>가 성공적으로 등록/업데이트되었습니다!`
      });
    } else {
      showToast("가이드 저장 실패: " + (res?.error || "오류"), "error");
    }
  });
};

const openNewFaqModal = () => {
  document.getElementById("faqModalTitle").textContent = "신규 e호조 지출 가이드 등록";
  document.getElementById("faqForm").reset();
  document.getElementById("faqFormId").value = "";
  document.getElementById("faqModal").classList.add("active");
};

const escapeHtml = (str) => {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
};

// Startup Event
window.addEventListener("DOMContentLoaded", () => {
  if (window.pywebview) {
    initApp();
  } else {
    window.addEventListener("pywebviewready", initApp);
  }
});
