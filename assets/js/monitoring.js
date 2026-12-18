/* Monitoring: problems, hosts, latest data, maps. Semua dari API. */
(function () {
  "use strict";

  const {
    escapeHtml,
    timeAgo,
    formatPercent,
    formatBytes,
    formatUptime,
    STATUS_META,
    SEVERITY_META,
    availabilityClass,
    TYPE_LABELS,
  } = window.NMSFormat;

  const VIEWS = {
    problems: { label: "Masalah", desc: "Pantau seluruh masalah aktif di jaringan." },
    hosts: { label: "Daftar Host", desc: "Daftar host terdaftar beserta ketersediaan 24 jam." },
    "latest-data": { label: "Data terbaru", desc: "Nilai terakhir yang dikumpulkan dari seluruh perangkat." },
    maps: { label: "Peta", desc: "Topologi jaringan berdasarkan uplink (induk)." },
  };

  const views = document.querySelectorAll("[data-view]");
  const viewTitle = document.getElementById("view-title");
  const viewDesc = document.getElementById("view-desc");

  function currentView() {
    const raw = window.location.hash.replace(/^#/, "");
    return Object.prototype.hasOwnProperty.call(VIEWS, raw) ? raw : "problems";
  }

  let current = currentView();

  function activateView() {
    current = currentView();
    const meta = VIEWS[current];
    views.forEach((view) => {
      view.hidden = view.dataset.view !== current;
    });
    viewTitle.textContent = meta.label;
    viewDesc.textContent = meta.desc;
    window.NMSFormat.setDocumentTitle(meta.label, "Pemantauan");
    if (current === "problems") loadProblems();
    else if (current === "hosts") loadHosts();
    else if (current === "latest-data") loadLatest();
    else if (current === "maps") loadMaps();
  }

  window.addEventListener("hashchange", activateView);
  document.getElementById("refresh").addEventListener("click", activateView);

  function whenReady(fn) {
    if (window.__nmsMe) fn();
    else window.addEventListener("nms:me-ready", fn, { once: true });
  }

  function debounce(fn, ms) {
    let timer = null;
    return (...args) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => fn(...args), ms);
    };
  }

  /* =====================================================
     Problems
     ===================================================== */

  const problemRows = document.getElementById("problem-rows");
  const problemCount = document.getElementById("problem-count");
  const problemSearch = document.getElementById("problem-search");
  const problemSeverity = document.getElementById("problem-severity");
  const problemUnacked = document.getElementById("problem-unacked");
  const sevCards = document.querySelectorAll(".stat--filter[data-sev]");

  let problemsCache = [];
  let severityFilter = ""; // kosong = semua

  function problemDuration(startedAt) {
    const start = window.NMSFormat.parseServerTs(startedAt);
    if (!start) return "-";
    const minutes = Math.max(0, Math.floor((Date.now() - start.getTime()) / 60000));
    const days = Math.floor(minutes / 1440);
    const hours = Math.floor((minutes % 1440) / 60);
    const mins = minutes % 60;
    if (days > 0) return `${days} hari ${hours} jam`;
    if (hours > 0) return `${hours} jam ${mins} menit`;
    return `${mins} menit`;
  }

  function renderProblems() {
    const query = problemSearch.value.trim().toLowerCase();
    const severity = problemSeverity.value;
    const onlyUnacked = problemUnacked.checked;

    const visible = problemsCache.filter((problem) => {
      if (severityFilter && problem.severity !== severityFilter) return false;
      if (severity !== "all" && problem.severity !== severity) return false;
      if (onlyUnacked && problem.acked_at) return false;
      if (query) {
        const haystack = `${problem.message} ${problem.device_name} ${problem.device_ip} ${problem.kind}`.toLowerCase();
        if (!haystack.includes(query)) return false;
      }
      return true;
    });

    const unackedCount = problemsCache.filter((p) => !p.acked_at).length;
    problemCount.textContent = problemsCache.length === 0
      ? "Tidak ada masalah terbuka"
      : `${problemsCache.length} masalah · ${unackedCount} belum diakui`;

    // Kartu severity selalu dari data nyata.
    for (const sev of Object.keys(SEVERITY_META)) {
      const open = problemsCache.filter((p) => p.severity === sev);
      const item = document.getElementById(`sev-${sev}`);
      const meta = document.getElementById(`sev-${sev}-meta`);
      if (item) {
        item.textContent = String(open.length);
        const unacked = open.filter((p) => !p.acked_at).length;
        meta.textContent = open.length === 0
          ? "Tidak ada"
          : unacked === 0 ? "Semua diakui" : `${unacked} belum diakui`;
      }
    }

    if (visible.length === 0) {
      problemRows.innerHTML = problemsCache.length === 0
        ? '<tr class="empty-row"><td colspan="6">Tidak ada masalah terbuka. Jaringan sehat.</td></tr>'
        : '<tr class="empty-row"><td colspan="6">Tidak ada masalah yang cocok dengan filter saat ini.</td></tr>';
      return;
    }

    problemRows.innerHTML = visible
      .map((problem) => {
        const sev = SEVERITY_META[problem.severity] || SEVERITY_META.information;
        const acked = !!problem.acked_at;
        return (
          `<tr data-severity="${escapeHtml(problem.severity)}">` +
          `<td><span class="${escapeHtml(sev.cls)}">${escapeHtml(sev.label)}</span></td>` +
          `<td><strong>${escapeHtml(problem.message)}</strong></td>` +
          `<td><a class="cell-link" href="inventory.html#host/${problem.device_id}">${escapeHtml(problem.device_name)}</a><span class="cell-sub mono">${escapeHtml(problem.device_ip)}</span></td>` +
          `<td class="mono">${escapeHtml(window.NMSFormat.formatDateTime(problem.started_at))}</td>` +
          `<td class="mono">${escapeHtml(problemDuration(problem.started_at))}</td>` +
          `<td><button class="ack-toggle${acked ? " is-ack" : ""}" type="button" data-ack="${acked ? "true" : "false"}" data-id="${problem.id}" aria-pressed="${acked}">${acked ? "Diakui" : "Belum diakui"}</button></td>` +
          `</tr>`
        );
      })
      .join("");
  }

  async function loadProblems() {
    try {
      const data = await window.apiFetch("/api/problems?status=open&limit=200");
      problemsCache = data.problems || [];
    } catch (error) {
      problemRows.innerHTML = `<tr class="empty-row"><td colspan="6">Gagal memuat masalah: ${escapeHtml(error.message)}</td></tr>`;
      return;
    }
    renderProblems();
  }

  sevCards.forEach((card) => {
    card.addEventListener("click", () => {
      const sev = card.dataset.sev;
      const next = severityFilter === sev ? "" : sev;
      severityFilter = next;
      sevCards.forEach((candidate) => {
        const active = candidate.dataset.sev === next;
        candidate.setAttribute("aria-pressed", String(active));
        candidate.classList.toggle("is-active", active);
      });
      renderProblems();
    });
  });

  problemSearch.addEventListener("input", debounce(renderProblems, 200));
  problemSeverity.addEventListener("change", renderProblems);
  problemUnacked.addEventListener("change", renderProblems);

  problemRows.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-id]");
    if (!button) return;
    const id = Number(button.dataset.id);
    const acked = button.dataset.ack !== "true";
    try {
      await window.apiFetch(`/api/problems/${id}/ack`, { method: "POST", body: { acked } });
      const problem = problemsCache.find((item) => item.id === id);
      if (problem) {
        problem.acked_at = acked ? new Date().toISOString() : null;
        problem.acked_by = acked ? (window.__nmsMe || {}).username : null;
      }
      renderProblems();
      window.dispatchEvent(new CustomEvent("nms:problems-changed"));
    } catch (error) {
      button.textContent = error.message || "Gagal";
    }
  });

  /* =====================================================
     Hosts
     ===================================================== */

  const hostRows = document.getElementById("host-rows");
  const hostCount = document.getElementById("host-count");
  const hostInterval = document.getElementById("host-interval");
  const hostSearch = document.getElementById("host-search");
  const hostStatus = document.getElementById("host-status");
  const hostGroup = document.getElementById("host-group");
  const hostPrev = document.getElementById("host-prev");
  const hostNext = document.getElementById("host-next");
  const hostPageInfo = document.getElementById("host-page-info");

  const hostState = { page: 1, total: 0, pages: 1, interval: 60 };

  async function loadHosts() {
    hostInterval.textContent = String(hostState.interval);
    const params = new URLSearchParams();
    params.set("page", String(hostState.page));
    params.set("per_page", "10");
    if (hostSearch.value.trim()) params.set("search", hostSearch.value.trim());
    if (hostStatus.value) params.set("status", hostStatus.value);
    if (hostGroup.value) params.set("group", hostGroup.value);

    let data;
    try {
      data = await window.apiFetch(`/api/devices?${params.toString()}`);
    } catch (error) {
      hostRows.innerHTML = `<tr class="empty-row"><td colspan="7">Gagal memuat host: ${escapeHtml(error.message)}</td></tr>`;
      return;
    }
    hostState.total = data.total || 0;
    hostState.pages = data.pages || 1;
    hostCount.textContent = `${hostState.total} host`;

    document.getElementById("host-total").textContent = String(hostState.total);
    const devices = data.devices || [];
    const settings = window.__nmsSettings || {};
    hostState.interval = Number(settings.default_poll_interval || 60);
    hostInterval.textContent = String(hostState.interval);

    if (devices.length === 0) {
      const filtered = hostSearch.value.trim() || hostStatus.value || hostGroup.value;
      hostRows.innerHTML = filtered
        ? '<tr class="empty-row"><td colspan="7">Tidak ada host yang cocok dengan filter saat ini.</td></tr>'
        : '<tr class="empty-row"><td colspan="7">Belum ada host. Tambahkan perangkat pertama lewat tombol Tambah perangkat.</td></tr>';
    } else {
      hostRows.innerHTML = devices
        .map((device) => {
          const meta = STATUS_META[device.status] || STATUS_META.unknown;
          return (
            `<tr data-status="${escapeHtml(device.status)}">` +
            `<td><a class="cell-link" href="inventory.html#host/${device.id}">${escapeHtml(device.name)}</a><span class="cell-sub">${escapeHtml(TYPE_LABELS[device.type] || device.type)}</span></td>` +
            `<td data-avail="${device.availability_24h == null ? "" : device.availability_24h}"><span class="avail ${availabilityClass(device.availability_24h)}">${device.availability_24h == null ? "-" : formatPercent(device.availability_24h)}</span></td>` +
            `<td class="mono">${escapeHtml(device.ip)}</td>` +
            `<td>${escapeHtml(device.group_name || "-")}</td>` +
            `<td>${escapeHtml(device.location || "-")}</td>` +
            `<td><span class="status ${escapeHtml(meta.cls)}">${escapeHtml(meta.label)}</span>${device.check_reason && (device.status === "offline" || device.status === "degraded") ? `<span class="cell-sub">${escapeHtml(device.check_reason)}</span>` : ""}</td>` +
            `<td class="mono">${device.last_checked ? escapeHtml(timeAgo(device.last_checked)) : (device.last_seen ? escapeHtml(timeAgo(device.last_seen)) : "Belum diperiksa")}</td>` +
            `</tr>`
          );
        })
        .join("");
    }
    hostPageInfo.textContent = `Halaman ${data.page} dari ${hostState.pages}`;
    hostPrev.disabled = data.page <= 1;
    hostNext.disabled = data.page >= hostState.pages;
  }

  async function loadHostStats() {
    try {
      const summary = await window.apiFetch("/api/summary");
      document.getElementById("host-online").textContent = String(summary.online || 0);
      document.getElementById("host-online-meta").textContent = summary.total
        ? `${formatPercent((summary.online / summary.total) * 100, 1)} ketersediaan`
        : "-";
      document.getElementById("host-down").textContent = String((summary.offline || 0) + (summary.degraded || 0));
      document.getElementById("host-maintenance").textContent = String(summary.maintenance || 0);
    } catch {
      /* kartu stats opsional */
    }
  }

  async function loadGroupOptions() {
    try {
      const data = await window.apiFetch("/api/groups");
      const options = (data.groups || []).map((g) => `<option value="${g.id}">${escapeHtml(g.name)}</option>`).join("");
      hostGroup.innerHTML = `<option value="">Semua grup</option>${options}`;
      document.getElementById("map-group").innerHTML = `<option value="all">Semua grup</option>${options}`;
    } catch {
      /* biarkan hanya "Semua grup" */
    }
  }

  hostSearch.addEventListener("input", debounce(() => { hostState.page = 1; loadHosts(); }, 250));
  hostStatus.addEventListener("change", () => { hostState.page = 1; loadHosts(); });
  hostGroup.addEventListener("change", () => { hostState.page = 1; loadHosts(); });
  hostPrev.addEventListener("click", () => { if (hostState.page > 1) { hostState.page -= 1; loadHosts(); } });
  hostNext.addEventListener("click", () => { if (hostState.page < hostState.pages) { hostState.page += 1; loadHosts(); } });
  document.getElementById("host-add").addEventListener("click", () => window.openDeviceForm());

  /* =====================================================
     Latest data
     ===================================================== */

  const latestRows = document.getElementById("latest-rows");

  async function loadLatest() {
    let data;
    try {
      data = await window.apiFetch("/api/devices?per_page=100");
    } catch (error) {
      latestRows.innerHTML = `<tr class="empty-row"><td colspan="8">Gagal memuat data: ${escapeHtml(error.message)}</td></tr>`;
      return;
    }
    const devices = data.devices || [];
    if (devices.length === 0) {
      latestRows.innerHTML = '<tr class="empty-row"><td colspan="8">Belum ada perangkat. Tambahkan perangkat untuk melihat data terbaru.</td></tr>';
      return;
    }
    latestRows.innerHTML = devices
      .map((device) => {
        const cpu = device.cpu_pct == null ? "-" : formatPercent(device.cpu_pct, 0);
        const mem = device.mem_pct == null ? "-" : formatPercent(device.mem_pct, 0);
        const storage = device.storage_pct == null ? "-" : formatPercent(device.storage_pct, 0);
        const temp = device.temp_c == null ? "-" : `${Number(device.temp_c).toFixed(1)} °C`;
        const latency = device.latency_ms == null ? "-" : `${Number(device.latency_ms).toFixed(0)} ms`;
        return (
          `<tr>` +
          `<td><a class="cell-link" href="inventory.html#host/${device.id}">${escapeHtml(device.name)}</a><span class="cell-sub">${escapeHtml(TYPE_LABELS[device.type] || device.type)}</span></td>` +
          `<td class="mono">${escapeHtml(latency)}</td>` +
          `<td class="mono">${escapeHtml(cpu)}</td>` +
          `<td class="mono">${escapeHtml(mem)}</td>` +
          `<td class="mono">${escapeHtml(storage)}</td>` +
          `<td class="mono">${escapeHtml(temp)}</td>` +
          `<td class="mono">${escapeHtml(formatUptime(device.uptime_s))}</td>` +
          `<td><a class="cell-link" href="inventory.html#host/${device.id}">Detail</a></td>` +
          `</tr>`
        );
      })
      .join("");
  }

  /* =====================================================
     Maps: topologi dinamis dari /api/topology
     ===================================================== */

  const svg = document.getElementById("topology-svg");
  const mapGroup = document.getElementById("map-group");
  const mapStatus = document.getElementById("map-status");
  const mapSearch = document.getElementById("map-search");
  const mapUnlinked = document.getElementById("map-unlinked");
  const mapUnlinkedCount = document.getElementById("map-unlinked-count");
  const mapFilterReset = document.getElementById("map-filter-reset");
  const mapRelate = document.getElementById("map-relate");
  const mapSubtitle = document.getElementById("map-subtitle");
  const mapTruncation = document.getElementById("map-truncation");
  const mapState = document.getElementById("map-state");
  const mapStateText = document.getElementById("map-state-text");
  const mapStateAction = document.getElementById("map-state-action");
  const mapNote = document.getElementById("map-note");
  const mapScroll = document.getElementById("map-scroll");
  const mapLegendFiber = document.getElementById("map-legend-fiber");
  const mapLegendUnlinked = document.getElementById("map-legend-unlinked");
  const mapDetailEmpty = document.getElementById("map-detail-empty");
  const mapDetailContent = document.getElementById("map-detail-content");
  const mapDetailUplink = document.getElementById("map-detail-uplink");
  const mapUplinkField = document.getElementById("map-uplink-field");
  const mapUplink = document.getElementById("map-uplink");
  const mapUplinkSave = document.getElementById("map-uplink-save");
  const mapUplinkStatus = document.getElementById("map-uplink-status");
  const NS = "http://www.w3.org/2000/svg";
  const MAP_GHOST_ID = "__relasi__";
  const NODE_W = 170;
  const NODE_H = 56;
  const GAP_X = 26;
  const GAP_Y = 84;
  const PAD = 30;

  function statusClass(status) {
    if (status === "online") return "map-node--ok";
    if (status === "degraded") return "map-node--warn";
    if (status === "offline") return "map-node--down";
    return "map-node--idle";
  }

  function el(name, attrs, parent) {
    const node = document.createElementNS(NS, name);
    for (const [key, value] of Object.entries(attrs || {})) {
      node.setAttribute(key, value);
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  let topologyData = null;
  let selectedId = null;
  const mapFilters = { status: "all", query: "", onlyUnlinked: false };

  function mapNodes() {
    return (topologyData && topologyData.nodes) || [];
  }

  function mapNodeById(id) {
    return mapNodes().find((node) => node.id === id) || null;
  }

  function canEditTopology() {
    const role = (window.__nmsMe || {}).role;
    return role === "admin" || role === "operator";
  }

  function descendantIds(nodes, rootId) {
    const children = new Map();
    for (const node of nodes) {
      if (node.parent_id == null) continue;
      if (!children.has(node.parent_id)) children.set(node.parent_id, []);
      children.get(node.parent_id).push(node.id);
    }
    const result = new Set();
    const stack = [...(children.get(rootId) || [])];
    while (stack.length) {
      const id = stack.pop();
      if (result.has(id)) continue;
      result.add(id);
      stack.push(...(children.get(id) || []));
    }
    return result;
  }

  function populateUplinkEditorIfNeeded(node, preserveEditor) {
    if (preserveEditor && !mapUplinkField.hidden) return;
    populateUplinkEditor(node);
  }

  function populateUplinkEditor(node) {
    if (!canEditTopology()) {
      mapUplinkField.hidden = true;
      mapUplink.innerHTML = "";
      return;
    }
    mapUplinkField.hidden = false;
    mapUplink.innerHTML = "";

    const addOption = (label, value) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      mapUplink.appendChild(option);
    };

    addOption("Tanpa uplink", "");
    const excluded = descendantIds(mapNodes(), node.id);
    let currentListed = false;
    for (const candidate of mapNodes()) {
      if (candidate.id === node.id || excluded.has(candidate.id)) continue;
      if (candidate.id === node.parent_id) currentListed = true;
      addOption(`${candidate.name} · ${candidate.ip}`, String(candidate.id));
    }
    if (node.parent_id != null && !currentListed) {
      if (node.parent_name) {
        addOption(`${node.parent_name} (di luar tampilan)`, String(node.parent_id));
      } else {
        addOption(`Perangkat #${node.parent_id} (tidak ditemukan)`, String(node.parent_id));
      }
    }

    mapUplink.value = node.parent_id == null ? "" : String(node.parent_id);
    mapUplink.dataset.original = mapUplink.value;
    mapUplinkSave.disabled = true;
    mapUplinkSave.classList.remove("is-busy");
    mapUplinkSave.textContent = "Simpan relasi";
    mapUplinkStatus.textContent = "";
    mapUplinkStatus.classList.remove("is-pending", "is-error");
  }

  function updateUplinkDirty() {
    const original = mapUplink.dataset.original || "";
    const dirty = mapUplink.value !== original;
    mapUplinkSave.disabled = !dirty;
    mapUplinkSave.classList.remove("is-busy");
    mapUplinkSave.textContent = "Simpan relasi";
    mapUplinkStatus.textContent = dirty ? "Belum disimpan." : "";
    mapUplinkStatus.classList.toggle("is-pending", dirty);
    mapUplinkStatus.classList.remove("is-error");
  }

  function isUplinkDirty() {
    return !mapUplinkField.hidden && Boolean(mapUplinkSave) && !mapUplinkSave.disabled;
  }

  function startRelateFlow() {
    if (!topologyData || !mapNodes().length) return;
    if (visibleMapNodes(topologyData).length === 0) resetClientFilters();
    const pool = visibleMapNodes(topologyData);
    const target = pool.find((node) => !node.parent_id) || pool[0] || mapNodes()[0];
    if (!target) return;
    selectNode(target.id);
    mapUplink.focus();
  }

  async function saveUplink() {
    if (!canEditTopology() || selectedId == null) return;
    const parentId = mapUplink.value ? Number(mapUplink.value) : null;
    if (mapUplink.value === (mapUplink.dataset.original || "")) return;
    mapUplinkSave.disabled = true;
    mapUplinkSave.classList.add("is-busy");
    mapUplinkSave.textContent = "Menyimpan...";
    mapUplinkStatus.textContent = "Menyimpan relasi...";
    mapUplinkStatus.classList.add("is-pending");
    mapUplinkStatus.classList.remove("is-error");
    try {
      await window.apiFetch(`/api/devices/${selectedId}/uplink`, {
        method: "PATCH",
        body: { parent_id: parentId },
      });
      if (mapFilters.onlyUnlinked) mapFilters.onlyUnlinked = false;
      window.NMSUi.toast("Relasi disimpan.");
      await loadMaps({ silent: true });
      if (selectedId != null) {
        selectNode(selectedId);
        mapUplinkStatus.textContent = "Tersimpan.";
        mapUplinkStatus.classList.remove("is-pending");
        mapUplinkSave.classList.remove("is-busy");
        mapUplinkSave.textContent = "Simpan relasi";
      }
    } catch (error) {
      mapUplinkStatus.classList.remove("is-pending");
      mapUplinkStatus.classList.add("is-error");
      mapUplinkStatus.textContent = error.message;
      mapUplinkSave.classList.remove("is-busy");
      mapUplinkSave.disabled = false;
      mapUplinkSave.textContent = "Simpan relasi";
    }
  }

  function visibleMapNodes(data) {
    const query = mapFilters.query.trim().toLowerCase();
    return ((data && data.nodes) || []).filter((node) => {
      if (mapFilters.status !== "all" && node.status !== mapFilters.status) return false;
      if (mapFilters.onlyUnlinked && node.parent_id) return false;
      if (query) {
        const haystack = `${node.name} ${node.ip}`.toLowerCase();
        if (!haystack.includes(query)) return false;
      }
      return true;
    });
  }

  function layoutTopology(nodes, showGhost) {
    const byId = new Map(nodes.map((node) => [node.id, node]));
    const children = new Map();
    const roots = [];
    for (const node of nodes) {
      if (node.parent_id && byId.has(node.parent_id)) {
        if (!children.has(node.parent_id)) children.set(node.parent_id, []);
        children.get(node.parent_id).push(node);
      } else {
        roots.push(node);
      }
    }

    let ghostId = null;
    if (showGhost) {
      ghostId = MAP_GHOST_ID;
      const ghost = {
        id: ghostId,
        name: "Relasi belum diatur",
        ip: "",
        type: "ghost",
        status: "ghost",
        parent_id: null,
      };
      children.set(ghostId, roots.slice());
      roots.length = 0;
      roots.push(ghost);
      byId.set(ghostId, ghost);
    }

    // Penjenjangan BFS dari akar; simpul tanpa akar masuk level 0.
    const level = new Map();
    const queue = roots.map((root) => [root, 0]);
    const visited = new Set();
    while (queue.length) {
      const [node, lvl] = queue.shift();
      if (visited.has(node.id)) continue;
      visited.add(node.id);
      level.set(node.id, lvl);
      for (const child of children.get(node.id) || []) {
        queue.push([child, lvl + 1]);
      }
    }
    const allNodes = showGhost ? [...nodes, byId.get(MAP_GHOST_ID)] : nodes;
    for (const node of allNodes) {
      if (!level.has(node.id)) level.set(node.id, 0);
    }

    const levels = new Map();
    for (const node of allNodes) {
      const lvl = level.get(node.id);
      if (!levels.has(lvl)) levels.set(lvl, []);
      levels.get(lvl).push(node);
    }
    for (const list of levels.values()) {
      list.sort((a, b) => a.name.localeCompare(b.name));
    }
    return { levels, children, byId, ghostId };
  }

  function updateMapChrome() {
    const nodes = mapNodes();
    mapUnlinkedCount.textContent = String(nodes.filter((node) => !node.parent_id).length);
    mapUnlinked.classList.toggle("is-active", mapFilters.onlyUnlinked);
    mapUnlinked.setAttribute("aria-pressed", String(mapFilters.onlyUnlinked));
    mapFilterReset.hidden = !(mapFilters.status !== "all" || mapFilters.query || mapFilters.onlyUnlinked);
    mapRelate.hidden = !canEditTopology() || !nodes.length;
  }

  function showMapState(text, actionLabel, handler) {
    mapStateText.textContent = text;
    mapStateAction.hidden = !actionLabel;
    mapStateAction.textContent = actionLabel || "";
    mapStateAction.onclick = handler || null;
    mapState.hidden = false;
    mapScroll.hidden = true;
    mapNote.hidden = true;
  }

  function hideMapState() {
    mapState.hidden = true;
    mapScroll.hidden = false;
  }

  function resetClientFilters() {
    mapFilters.status = "all";
    mapFilters.query = "";
    mapFilters.onlyUnlinked = false;
    mapStatus.value = "all";
    mapSearch.value = "";
    mapUnlinked.setAttribute("aria-pressed", "false");
    mapUnlinked.classList.remove("is-active");
    if (topologyData) {
      updateMapChrome();
      renderTopology(topologyData);
    }
  }

  function renderTopology(data) {
    const sameData = topologyData === data;
    topologyData = data;
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    const nodes = data.nodes || [];
    const total = data.total == null ? nodes.length : data.total;
    const fiberCount = (data.fiber_links || []).length;
    const online = nodes.filter((node) => node.status === "online").length;
    const uplinkCount = nodes.filter((node) => node.parent_id).length;

    document.getElementById("map-total").textContent = String(total);
    document.getElementById("map-total-meta").textContent = data.truncated
      ? `Menampilkan ${nodes.length} dari ${total}`
      : "Pada topologi";
    document.getElementById("map-online").textContent = String(online);
    document.getElementById("map-online-pct").textContent = nodes.length ? `${Math.round((online / nodes.length) * 100)}%` : "-";
    document.getElementById("map-degraded").textContent = String(nodes.filter((node) => node.status === "degraded").length);
    document.getElementById("map-offline").textContent = String(nodes.filter((node) => node.status === "offline").length);
    mapSubtitle.textContent = `${total} perangkat · ${uplinkCount} punya uplink · ${fiberCount} link fiber`;

    mapTruncation.hidden = !data.truncated;
    if (data.truncated) {
      mapTruncation.textContent = `Topologi dipotong: menampilkan ${nodes.length} dari ${total} perangkat. Pilih grup untuk menyaring.`;
    }

    mapLegendFiber.hidden = fiberCount === 0;
    updateMapChrome();

    if (nodes.length === 0) {
      mapLegendUnlinked.hidden = true;
      clearSelection();
      if (data.group != null) {
        showMapState("Grup ini belum punya perangkat.", "Tampilkan semua grup", () => {
          mapGroup.value = "all";
          loadMaps();
        });
      } else {
        showMapState("Belum ada perangkat pada topologi.", "Buka Inventaris", () => {
          window.location.href = "inventory.html#hosts";
        });
      }
      return;
    }

    const visible = visibleMapNodes(data);
    const visibleIds = new Set(visible.map((node) => node.id));
    const drawableEdges = (data.edges || []).filter(
      (edge) => visibleIds.has(edge.from) && visibleIds.has(edge.to)
    );
    const showGhost = nodes.every((node) => !node.parent_id);
    const uplinkOutside = !showGhost && visible.some((node) => node.parent_id) && drawableEdges.length === 0;
    mapLegendUnlinked.hidden = !showGhost;
    mapNote.hidden = true;
    if (showGhost) {
      mapNote.textContent = `Relasi belum diatur. 0 dari ${nodes.length} perangkat punya uplink.`;
      mapNote.hidden = false;
    } else if (uplinkOutside) {
      mapNote.textContent = "Uplink berada di luar tampilan saat ini.";
      mapNote.hidden = false;
    }

    if (visible.length === 0) {
      clearSelection();
      showMapState("Tidak ada perangkat yang cocok dengan filter.", "Hapus filter", resetClientFilters);
      return;
    }

    hideMapState();
    const { levels, children, byId, ghostId } = layoutTopology(visible, showGhost);
    const levelKeys = [...levels.keys()].sort((a, b) => a - b);
    const maxPerRow = Math.max(...levelKeys.map((lvl) => levels.get(lvl).length), 1);
    const width = PAD * 2 + maxPerRow * NODE_W + (maxPerRow - 1) * GAP_X;
    const height = PAD * 2 + levelKeys.length * NODE_H + (levelKeys.length - 1) * GAP_Y;
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.style.minWidth = `${Math.min(width, 1400)}px`;

    const positions = new Map();
    levelKeys.forEach((lvl, rowIndex) => {
      const list = levels.get(lvl);
      const rowWidth = list.length * NODE_W + (list.length - 1) * GAP_X;
      let x = (width - rowWidth) / 2;
      const y = PAD + rowIndex * (NODE_H + GAP_Y);
      for (const node of list) {
        positions.set(node.id, { x, y });
        x += NODE_W + GAP_X;
      }
    });

    if (ghostId) {
      const from = positions.get(ghostId);
      for (const child of children.get(ghostId) || []) {
        const to = positions.get(child.id);
        if (!from || !to) continue;
        el(
          "path",
          {
            class: "map-link map-link--ghost",
            d: `M${from.x + NODE_W / 2} ${from.y + NODE_H} C ${from.x + NODE_W / 2} ${from.y + NODE_H + GAP_Y / 2}, ${to.x + NODE_W / 2} ${to.y - GAP_Y / 2}, ${to.x + NODE_W / 2} ${to.y}`,
          },
          svg
        );
      }
    }

    for (const edge of data.edges || []) {
      const from = positions.get(edge.from);
      const to = positions.get(edge.to);
      if (!from || !to) continue;
      const parent = byId.get(edge.from);
      const linkCls = parent && parent.status === "offline" ? "map-link map-link--down"
        : parent && parent.status === "degraded" ? "map-link map-link--warn"
        : "map-link";
      el(
        "path",
        {
          class: linkCls,
          d: `M${from.x + NODE_W / 2} ${from.y + NODE_H} C ${from.x + NODE_W / 2} ${from.y + NODE_H + GAP_Y / 2}, ${to.x + NODE_W / 2} ${to.y - GAP_Y / 2}, ${to.x + NODE_W / 2} ${to.y}`,
        },
        svg
      );
    }

    // Garis fiber digambar di atas garis parent-child, berwarna sesuai status link.
    for (const fiber of data.fiber_links || []) {
      const from = positions.get(fiber.device_a_id);
      const to = positions.get(fiber.device_b_id);
      if (!from || !to) continue;
      const fiberCls =
        fiber.status === "crit" ? "map-fiber-link map-fiber-link--crit"
        : fiber.status === "warn" ? "map-fiber-link map-fiber-link--warn"
        : fiber.status === "unknown" ? "map-fiber-link map-fiber-link--unknown"
        : "map-fiber-link";
      const path = el(
        "path",
        {
          class: fiberCls,
          d: `M${from.x + NODE_W / 2} ${from.y + NODE_H / 2} C ${from.x + NODE_W / 2 + 70} ${from.y - 70}, ${to.x + NODE_W / 2 - 70} ${to.y + NODE_H / 2 - 70}, ${to.x + NODE_W / 2} ${to.y + NODE_H / 2}`,
        },
        svg
      );
      el("title", {}, path).textContent =
        `${fiber.name} · A→B ${fiber.attenuation_ab_db == null ? "-" : `${Number(fiber.attenuation_ab_db).toFixed(2)} dB`}`;
    }

    if (ghostId) {
      const pos = positions.get(ghostId);
      const ghost = el("g", { class: "map-node map-node--ghost", "aria-hidden": "true" }, svg);
      el("rect", { x: pos.x, y: pos.y, width: NODE_W, height: NODE_H, rx: 12 }, ghost);
      const nameText = el("text", { class: "map-node__name", x: pos.x + 14, y: pos.y + 23 }, ghost);
      nameText.textContent = "Relasi belum diatur";
      const metaText = el("text", { class: "map-node__meta", x: pos.x + 14, y: pos.y + 40 }, ghost);
      metaText.textContent = `0 dari ${nodes.length} punya uplink`;
    }

    for (const node of visible) {
      const pos = positions.get(node.id);
      if (!pos) continue;
      const statusMeta = STATUS_META[node.status] || STATUS_META.unknown;
      const group = el(
        "g",
        {
          class: `map-node ${statusClass(node.status)}`,
          tabindex: "0",
          role: "button",
          "aria-label": `${node.name}, ${statusMeta.label}${node.parent_id ? "" : ", tanpa uplink"}`,
          "data-id": String(node.id),
        },
        svg
      );
      el("rect", { x: pos.x, y: pos.y, width: NODE_W, height: NODE_H, rx: 12 }, group);
      el("circle", { class: "map-node__dot", cx: pos.x + 16, cy: pos.y + NODE_H / 2, r: 5 }, group);
      const nameText = el("text", { class: "map-node__name", x: pos.x + 28, y: pos.y + 23 }, group);
      nameText.textContent = node.name.length > 22 ? `${node.name.slice(0, 21)}…` : node.name;
      const metaText = el("text", { class: "map-node__meta", x: pos.x + 28, y: pos.y + 40 }, group);
      metaText.textContent = `${node.ip}${node.group_name ? ` · ${node.group_name}` : ""}`;
      el("title", {}, group).textContent = `${node.name} · ${node.ip}`;

      group.addEventListener("click", () => selectNode(node.id));
      group.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          selectNode(node.id);
        }
      });
    }

    if (selectedId != null && visible.some((node) => node.id === selectedId)) {
      selectNode(selectedId, sameData);
    } else {
      clearSelection();
    }
  }

  function selectNode(id, preserveEditor = false) {
    const node = mapNodeById(id);
    if (!node) {
      clearSelection();
      return;
    }
    selectedId = node.id;
    svg.querySelectorAll(".map-node[data-id]").forEach((item) => {
      item.classList.toggle("is-selected", Number(item.dataset.id) === node.id);
    });
    mapDetailEmpty.hidden = true;
    mapDetailContent.hidden = false;

    const statusMeta = STATUS_META[node.status] || STATUS_META.unknown;
    document.getElementById("map-detail-title").textContent = node.name;
    document.getElementById("map-detail-type").textContent = `${TYPE_LABELS[node.type] || node.type}${node.location ? ` · ${node.location}` : ""}`;
    document.getElementById("map-detail-ip").textContent = node.ip;
    const detailStatus = document.getElementById("map-detail-status");
    detailStatus.className = `status ${statusMeta.cls}`;
    detailStatus.textContent = statusMeta.label;
    document.getElementById("map-detail-latency").textContent = node.latency_ms == null ? "-" : `${Number(node.latency_ms).toFixed(0)} ms`;
    document.getElementById("map-detail-group").textContent = node.group_name || "-";
    document.getElementById("map-detail-location").textContent = node.location || "-";
    document.getElementById("map-detail-link").href = `inventory.html#host/${node.id}`;
    mapDetailUplink.textContent = node.parent_id
      ? (node.parent_name || `Perangkat #${node.parent_id}`)
      : "Tanpa uplink";
    populateUplinkEditorIfNeeded(node, preserveEditor);

    // Link fiber yang melibatkan perangkat ini (redaman A→B / B→A), termasuk ujung B non-perangkat.
    const fiberBlock = document.getElementById("map-fiber");
    const fiberList = document.getElementById("map-fiber-list");
    const fiberLinks = ((topologyData && (topologyData.fiber_links_all || topologyData.fiber_links)) || []).filter(
      (fiber) => fiber.device_a_id === node.id || fiber.device_b_id === node.id
    );
    if (fiberLinks.length === 0) {
      fiberBlock.hidden = true;
      fiberList.innerHTML = "";
    } else {
      fiberBlock.hidden = false;
      fiberList.innerHTML = fiberLinks
        .map((fiber) => {
          const isA = fiber.device_a_id === node.id;
          const direction = isA ? "ujung A → B" : "ujung B → A";
          const bLabel = fiber.device_b_name
            ? `${fiber.device_b_name} · ${fiber.port_b || "?"}`
            : (fiber.end_b_label || "Ujung B tidak terpantau");
          const att = isA ? fiber.attenuation_ab_db : fiber.attenuation_ba_db;
          const fiberMeta = fiber.status === "crit" ? "Kritis" : fiber.status === "warn" ? "Waspada" : fiber.status === "unknown" ? "Tidak diketahui" : "Normal";
          const statusCls = fiber.status === "crit" ? "avail avail--down" : fiber.status === "warn" ? "avail avail--warn" : fiber.status === "unknown" ? "avail" : "avail avail--ok";
          return (
            `<li><a class="linklike" href="fiber.html#links/${fiber.id}">${escapeHtml(fiber.name)}</a>` +
            `<span class="fiber-link-meta">${escapeHtml(direction)} · lawan: ${escapeHtml(bLabel)} · redaman <b>${att == null ? "-" : `${Number(att).toFixed(2)} dB`}</b> · ${escapeHtml(String(fiber.length_km))} km</span>` +
            `<span class="${statusCls}">${escapeHtml(fiberMeta)}</span></li>`
          );
        })
        .join("");
    }
  }

  function clearSelection() {
    selectedId = null;
    svg.querySelectorAll(".map-node").forEach((node) => node.classList.remove("is-selected"));
    mapDetailEmpty.hidden = false;
    mapDetailContent.hidden = true;
    mapUplinkField.hidden = true;
    mapUplinkStatus.textContent = "";
  }

  async function loadMaps(options = {}) {
    const silent = Boolean(options.silent);
    if (silent && isUplinkDirty()) return;

    const params = new URLSearchParams();
    if (mapGroup.value && mapGroup.value !== "all") params.set("group", mapGroup.value);

    if (!silent && !topologyData) {
      mapSubtitle.textContent = "Memuat topologi...";
      showMapState("Memuat topologi...", "", null);
    }

    try {
      const data = await window.apiFetch(`/api/topology?${params.toString()}`);
      renderTopology(data);
      updateMapChrome();
    } catch (error) {
      clearSelection();
      mapRelate.hidden = true;
      mapSubtitle.textContent = "Data topologi tidak tersedia.";
      showMapState(`Gagal memuat topologi: ${error.message}`, "Coba lagi", () => {
        showMapState("Memuat topologi...", "", null);
        loadMaps();
      });
    }
  }

  mapGroup.addEventListener("change", () => loadMaps());
  mapStatus.addEventListener("change", () => {
    mapFilters.status = mapStatus.value;
    updateMapChrome();
    if (topologyData) renderTopology(topologyData);
  });
  mapSearch.addEventListener("input", debounce(() => {
    mapFilters.query = mapSearch.value.trim();
    updateMapChrome();
    if (topologyData) renderTopology(topologyData);
  }, 200));
  mapUnlinked.addEventListener("click", () => {
    mapFilters.onlyUnlinked = !mapFilters.onlyUnlinked;
    updateMapChrome();
    if (topologyData) renderTopology(topologyData);
  });
  mapFilterReset.addEventListener("click", resetClientFilters);
  mapUplink.addEventListener("change", updateUplinkDirty);
  mapUplinkSave.addEventListener("click", saveUplink);
  mapRelate.addEventListener("click", startRelateFlow);

  /* =====================================================
     Boot
     ===================================================== */

  whenReady(() => {
    const role = (window.__nmsMe || {}).role;
    if (role !== "admin" && role !== "operator") {
      const add = document.getElementById("host-add");
      if (add) add.hidden = true;
    }
    activateView();
    loadGroupOptions();
    loadHostStats();
    // Pengaturan (interval default), opsional.
    window.apiFetch("/api/settings").then((res) => { window.__nmsSettings = res.settings || {}; }).catch(() => {});
    window.NMSStore.startAutoRefresh(() => {
      if (current === "problems") loadProblems();
      else if (current === "hosts") { loadHosts(); loadHostStats(); }
      else if (current === "latest-data") loadLatest();
      else if (current === "maps") loadMaps({ silent: true });
    }, 15000);
    window.addEventListener("nms:devices-changed", () => {
      window.NMSStore.invalidate();
      activateView();
    });
  });
})();
