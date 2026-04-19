import { ApiError, createScreenTrackerApi, resolveRuntimeMode } from "./api.js";
import { SHORT_SESSION_DEMO_DATE_KEY } from "./demo-short-sessions.js";
import {
  DEFAULT_MEDIUM_SEGMENT_STRATEGY,
  MEDIUM_SEGMENT_STRATEGY_OPTIONS,
  renderTimeline,
} from "./timeline.js";
import {
  CATEGORY_OPTIONS,
  formatDayHeading,
  formatDaySubtitle,
  formatDuration,
  formatTimeRange,
  getAppDisplayMeta,
  getCategoryMeta,
  getDayRange,
  getDisplayLabel,
  isToday,
  shiftDate,
  sumDurations,
} from "./utils.js";

const runtimeMode = resolveRuntimeMode();
const api = createScreenTrackerApi({ locationLike: globalThis.location });

const state = {
  runtimeMode,
  dateKey: runtimeMode.isDemo ? SHORT_SESSION_DEMO_DATE_KEY : getDayRange(new Date()).dateKey,
  sessions: [],
  stats: [],
  selectedSessionId: "",
  selectedDetail: null,
  searchQuery: "",
  filterCategory: "",
  mediumSegmentStrategy: DEFAULT_MEDIUM_SEGMENT_STRATEGY,
  activeView: "today",
  statsRangeDays: 7,
};

const dom = {};

document.addEventListener("DOMContentLoaded", () => {
  bindDom();
  populateCategoryOptions();
  bindEvents();
  applyTimelineStrategyState();
  applyComparisonBadge();
  renderDateHeader();
  applyModeNotice();
  refreshDashboard();
});

function bindDom() {
  Object.assign(dom, {
    navToday: document.querySelector(".nav-item.is-active"),
    navStats: document.querySelector("#navStats"),
    statsView: document.querySelector("#statsView"),
    statsRange7: document.querySelector("#statsRange7"),
    statsRange30: document.querySelector("#statsRange30"),
    statsByDayTable: document.querySelector("#statsByDayTable"),
    statsByAppTable: document.querySelector("#statsByAppTable"),
    statsByCategoryTable: document.querySelector("#statsByCategoryTable"),
    pageTitle: document.querySelector("#pageTitle"),
    pageSubtitle: document.querySelector("#pageSubtitle"),
    comparisonBadge: document.querySelector("#comparisonBadge"),
    prevDayButton: document.querySelector("#prevDayButton"),
    nextDayButton: document.querySelector("#nextDayButton"),
    todayButton: document.querySelector("#todayButton"),
    refreshButton: document.querySelector("#refreshButton"),
    healthStatus: document.querySelector("#healthStatus"),
    totalDuration: document.querySelector("#totalDuration"),
    sessionCount: document.querySelector("#sessionCount"),
    timelineRoot: document.querySelector("#timelineRoot"),
    statsGrid: document.querySelector("#statsGrid"),
    sessionList: document.querySelector("#sessionList"),
    detailEmpty: document.querySelector("#detailEmpty"),
    detailCard: document.querySelector("#detailCard"),
    detailCategoryBadge: document.querySelector("#detailCategoryBadge"),
    detailDuration: document.querySelector("#detailDuration"),
    detailLabel: document.querySelector("#detailLabel"),
    detailApps: document.querySelector("#detailApps"),
    detailWindowTitle: document.querySelector("#detailWindowTitle"),
    detailRange: document.querySelector("#detailRange"),
    detailScene: document.querySelector("#detailScene"),
    detailSource: document.querySelector("#detailSource"),
    detailRawCount: document.querySelector("#detailRawCount"),
    detailInterventions: document.querySelector("#detailInterventions"),
    feedbackBanner: document.querySelector("#feedbackBanner"),
    modeNotice: document.querySelector("#modeNotice"),
    timelineStrategyHint: document.querySelector("#timelineStrategyHint"),
    openCorrectionButton: document.querySelector("#openCorrectionButton"),
    correctionModal: document.querySelector("#correctionModal"),
    closeCorrectionButton: document.querySelector("#closeCorrectionButton"),
    correctionForm: document.querySelector("#correctionForm"),
    categorySelect: document.querySelector("#categorySelect"),
    labelInput: document.querySelector("#labelInput"),
    reasonInput: document.querySelector("#reasonInput"),
    clearTokenButton: document.querySelector("#clearTokenButton"),
    mockNavItems: document.querySelectorAll(".mock-nav-item"),
    searchInput: document.querySelector("#searchInput"),
    filterSelect: document.querySelector("#filterSelect"),
    timelineStrategyButtons: document.querySelectorAll("[data-medium-strategy]"),
  });
}

function bindEvents() {
  if (!state.runtimeMode.isDemo) {
    dom.prevDayButton.addEventListener("click", () => {
      state.dateKey = shiftDate(state.dateKey, -1);
      refreshDashboard();
    });

    dom.nextDayButton.addEventListener("click", () => {
      state.dateKey = shiftDate(state.dateKey, 1);
      refreshDashboard();
    });

    dom.todayButton.addEventListener("click", () => {
      state.dateKey = getDayRange(new Date()).dateKey;
      refreshDashboard();
    });
  }

  dom.refreshButton.addEventListener("click", () => {
    refreshDashboard({ keepSelection: state.selectedSessionId });
  });

  dom.openCorrectionButton.addEventListener("click", () => {
    if (state.selectedDetail && !state.runtimeMode.isDemo) {
      openCorrectionModal();
    }
  });

  dom.closeCorrectionButton.addEventListener("click", closeCorrectionModal);

  dom.clearTokenButton.addEventListener("click", () => {
    api.clearToken();
    showBanner("已清除浏览器中保存的 Token。", "info");
  });

  dom.categorySelect.addEventListener("change", () => {
    const meta = getCategoryMeta(dom.categorySelect.value);
    if (!dom.labelInput.value || CATEGORY_OPTIONS.some((item) => item.label === dom.labelInput.value)) {
      dom.labelInput.value = meta.label;
    }
  });

  dom.correctionModal.addEventListener("click", (event) => {
    if (event.target === dom.correctionModal) {
      closeCorrectionModal();
    }
  });

  dom.correctionForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await submitCorrection();
  });

  // ── 导航切换：今日 vs 统计 ──
  dom.navToday = document.querySelector(".nav-item.is-active") || dom.navToday;
  if (dom.navStats) {
    dom.navStats.addEventListener("click", () => switchView("stats"));
  }

  // 给「今日」按钮加一个 ID 或直接绑定，确保切回
  const todayNav = document.querySelector(".nav .nav-item:first-child");
  if (todayNav) {
    todayNav.addEventListener("click", () => switchView("today"));
  }

  // ── 统计页面的 7/30 天切换 ──
  if (dom.statsRange7) {
    dom.statsRange7.addEventListener("click", () => {
      state.statsRangeDays = 7;
      dom.statsRange7.classList.add("is-active");
      dom.statsRange30.classList.remove("is-active");
      loadStatsView();
    });
  }
  if (dom.statsRange30) {
    dom.statsRange30.addEventListener("click", () => {
      state.statsRangeDays = 30;
      dom.statsRange30.classList.add("is-active");
      dom.statsRange7.classList.remove("is-active");
      loadStatsView();
    });
  }

  for (const mockItem of dom.mockNavItems) {
    mockItem.addEventListener("click", () => {
      showBanner("该功能正在开发中，敬请期待！", "info");
      setTimeout(() => hideBanner(), 3000);
    });
  }

  dom.searchInput.addEventListener("input", (e) => {
    state.searchQuery = e.target.value.trim().toLowerCase();
    applyFilters();
  });

  dom.filterSelect.addEventListener("change", (e) => {
    state.filterCategory = e.target.value;
    applyFilters();
  });

  for (const button of dom.timelineStrategyButtons) {
    button.addEventListener("click", () => {
      const nextStrategy = button.dataset.mediumStrategy || DEFAULT_MEDIUM_SEGMENT_STRATEGY;
      if (nextStrategy === state.mediumSegmentStrategy) {
        return;
      }
      state.mediumSegmentStrategy = nextStrategy;
      applyTimelineStrategyState();
      applyFilters();
    });
  }
}

function applyFilters() {
  const filteredSessions = state.sessions.filter((session) => {
    if (state.filterCategory && session.category !== state.filterCategory) {
      return false;
    }
    if (state.searchQuery) {
      const q = state.searchQuery;
      const labelMatch = getDisplayLabel(session).toLowerCase().includes(q);
      const appMatch = (session.apps || []).some((appName) => {
        const displayMeta = getAppDisplayMeta(appName);
        return String(appName || "").toLowerCase().includes(q) || displayMeta.label.toLowerCase().includes(q);
      });
      return labelMatch || appMatch;
    }
    return true;
  });

  renderSessionList(filteredSessions);

  const range = getDayRange(state.dateKey);
  renderTimeline(dom.timelineRoot, filteredSessions, range, {
    selectedSessionId: state.selectedSessionId,
    onSelect: handleSessionSelect,
    mediumSegmentStrategy: state.mediumSegmentStrategy,
  });
}

function getActiveTimelineStrategy() {
  return MEDIUM_SEGMENT_STRATEGY_OPTIONS.find((option) => option.id === state.mediumSegmentStrategy)
    || MEDIUM_SEGMENT_STRATEGY_OPTIONS[0];
}

function applyTimelineStrategyState() {
  const activeStrategy = getActiveTimelineStrategy();

  if (dom.timelineStrategyHint) {
    dom.timelineStrategyHint.textContent = activeStrategy.description;
  }

  for (const button of dom.timelineStrategyButtons) {
    const isActive = button.dataset.mediumStrategy === activeStrategy.id;
    button.classList.toggle("is-active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
  }
}

function populateCategoryOptions() {
  dom.categorySelect.innerHTML = "";
  if (dom.filterSelect) {
    dom.filterSelect.innerHTML = '<option value="">全部类别</option>';
  }

  for (const option of CATEGORY_OPTIONS) {
    const element = document.createElement("option");
    element.value = option.id;
    element.textContent = option.label;
    dom.categorySelect.append(element);

    if (dom.filterSelect) {
      const filterEl = document.createElement("option");
      filterEl.value = option.id;
      filterEl.textContent = option.label;
      dom.filterSelect.append(filterEl);
    }
  }
}

function applyComparisonBadge() {
  const parts = [];
  const comparisonLabel = document.body.dataset.comparisonLabel || "";

  if (comparisonLabel) {
    parts.push(comparisonLabel);
  }
  if (state.runtimeMode.isDemo) {
    parts.push("演示数据");
  }

  if (!parts.length) {
    dom.comparisonBadge.classList.add("hidden");
    dom.comparisonBadge.textContent = "";
    return;
  }

  dom.comparisonBadge.textContent = parts.join(" · ");
  dom.comparisonBadge.classList.remove("hidden");
}

function renderDateHeader() {
  dom.pageTitle.textContent = formatDayHeading(state.dateKey);
  dom.pageSubtitle.textContent = state.runtimeMode.isDemo
    ? `${formatDaySubtitle(state.dateKey)} · 固定演示日`
    : `${formatDaySubtitle(state.dateKey)} · ${isToday(state.dateKey) ? "今日行为时间线" : "历史行为回顾"}`;
  dom.todayButton.disabled = state.runtimeMode.isDemo || isToday(state.dateKey);
}

function applyModeNotice() {
  if (window.location.protocol === "file:") {
    showModeNotice("当前页面是通过 file:// 打开的。由于后端未启用 CORS，请改用 http://127.0.0.1:5000/ui/index.html 访问。");
    return;
  }
  if (state.runtimeMode.isDemo) {
    showModeNotice("当前正在查看短会话演示数据，日期固定为 2026-04-11，适合并排比较三种时间线方案。");
    return;
  }
  hideModeNotice();
}

function showModeNotice(message) {
  dom.modeNotice.textContent = message;
  dom.modeNotice.className = "notice is-info";
}

function hideModeNotice() {
  dom.modeNotice.className = "notice hidden";
  dom.modeNotice.textContent = "";
}

function showBanner(message, tone = "info") {
  dom.feedbackBanner.textContent = message;
  dom.feedbackBanner.className = `notice is-${tone}`;
}

function hideBanner() {
  dom.feedbackBanner.className = "notice hidden";
  dom.feedbackBanner.textContent = "";
}

function setLoading(loading) {
  dom.refreshButton.disabled = loading;
  dom.prevDayButton.disabled = loading || state.runtimeMode.isDemo;
  dom.nextDayButton.disabled = loading || state.runtimeMode.isDemo;
  dom.todayButton.disabled = loading || state.runtimeMode.isDemo || isToday(state.dateKey);
  dom.openCorrectionButton.disabled = loading || !state.selectedDetail || state.runtimeMode.isDemo;
}

async function refreshDashboard({ keepSelection = state.selectedSessionId } = {}) {
  if (state.runtimeMode.isDemo) {
    state.dateKey = SHORT_SESSION_DEMO_DATE_KEY;
  }
  renderDateHeader();
  hideBanner();
  await refreshHealth();
  await loadDayData(keepSelection);
}

async function refreshHealth() {
  try {
    await api.health();
    if (state.runtimeMode.isDemo) {
      dom.healthStatus.textContent = "演示模式";
      dom.healthStatus.className = "status-pill is-demo";
      return;
    }
    dom.healthStatus.textContent = "后端在线";
    dom.healthStatus.className = "status-pill is-online";
  } catch {
    dom.healthStatus.textContent = "后端未连接";
    dom.healthStatus.className = "status-pill is-offline";
  }
}

async function loadDayData(preferredSessionId = "") {
  setLoading(true);

  try {
    const range = getDayRange(state.dateKey);
    const [sessionsPayload, statsPayload] = await Promise.all([
      api.listSessions(range),
      api.getStats(range),
    ]);

    const uniqueMap = new Map();
    for (const session of sessionsPayload.items || []) {
      if (!uniqueMap.has(session.session_id)) {
        uniqueMap.set(session.session_id, session);
      }
    }

    state.sessions = Array.from(uniqueMap.values());
    state.stats = statsPayload.items || [];
    renderOverview();
    renderStats();

    state.searchQuery = "";
    state.filterCategory = "";
    dom.searchInput.value = "";
    dom.filterSelect.value = "";

    state.selectedSessionId = resolveSelectedSessionId(preferredSessionId);
    applyFilters();

    if (state.selectedSessionId) {
      await loadSessionDetail(state.selectedSessionId);
    } else {
      clearDetail();
    }
  } catch (error) {
    state.sessions = [];
    state.stats = [];
    state.selectedSessionId = "";
    clearDetail();
    renderOverview();
    renderStats();
    applyFilters();
    showBanner(getErrorMessage(error), "error");
  } finally {
    setLoading(false);
  }
}

function resolveSelectedSessionId(preferredSessionId) {
  if (preferredSessionId && state.sessions.some((session) => session.session_id === preferredSessionId)) {
    return preferredSessionId;
  }
  return state.sessions[0]?.session_id || "";
}

function renderOverview() {
  dom.totalDuration.textContent = formatDuration(sumDurations(state.sessions));
  dom.sessionCount.textContent = `${state.sessions.length} 个会话`;
}

function renderStats() {
  dom.statsGrid.innerHTML = "";

  if (!state.stats.length) {
    dom.statsGrid.append(createEmptyState("当前日期还没有分类统计。"));
    return;
  }

  for (const item of state.stats) {
    const meta = getCategoryMeta(item.group);
    const card = document.createElement("article");
    card.className = "stat-card";
    card.dataset.category = item.group;

    const title = document.createElement("h3");
    title.textContent = meta.label;

    const duration = document.createElement("p");
    duration.textContent = formatDuration(item.duration_sec);

    const count = document.createElement("p");
    count.className = "muted";
    count.style.fontSize = "12px";
    count.style.marginTop = "4px";
    count.textContent = `${item.session_count} 个会话`;

    card.append(title, duration, count);
    dom.statsGrid.append(card);
  }
}

function createAppChip(appName) {
  const meta = getAppDisplayMeta(appName);
  const chip = document.createElement("span");
  chip.className = "app-chip";
  chip.title = String(appName || meta.label || "未知应用");
  chip.dataset.appKey = meta.canonicalKey;
  chip.style.borderColor = meta.chipBorder;
  chip.style.color = meta.textColor;

  const mark = document.createElement("span");
  mark.className = "app-chip-mark";
  mark.textContent = meta.badge;
  mark.style.background = meta.badgeBg;
  mark.style.color = meta.badgeTextColor;

  const label = document.createElement("span");
  label.className = "app-chip-label";
  label.textContent = meta.label;

  chip.append(mark, label);
  return chip;
}

function renderAppList(container, apps = [], { compact = false } = {}) {
  container.innerHTML = "";
  container.className = compact ? "app-chip-list is-compact" : "app-chip-list";

  if (!apps.length) {
    const empty = document.createElement("span");
    empty.className = "app-chip is-empty";
    empty.textContent = "未知应用";
    container.append(empty);
    return;
  }

  for (const appName of apps) {
    container.append(createAppChip(appName));
  }
}

function renderSessionList(sessionsToRender = state.sessions) {
  dom.sessionList.innerHTML = "";

  if (!sessionsToRender.length) {
    dom.sessionList.append(createEmptyState("当前没有可展示的会话。"));
    return;
  }

  for (const session of sessionsToRender) {
    const meta = getCategoryMeta(session.category);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "session-item";
    if (session.session_id === state.selectedSessionId) {
      button.classList.add("is-selected");
    }
    button.addEventListener("click", () => handleSessionSelect(session.session_id));

    const header = document.createElement("div");
    header.className = "session-item-header";

    const title = document.createElement("p");
    title.className = "session-item-title";
    title.textContent = getDisplayLabel(session);

    const badge = document.createElement("span");
    badge.className = "category-badge";
    badge.textContent = meta.shortLabel;
    badge.style.background = meta.soft;
    badge.style.color = meta.accent;

    header.append(title, badge);

    const apps = document.createElement("div");
    renderAppList(apps, session.apps || [], { compact: true });

    const footer = document.createElement("div");
    footer.className = "session-item-footer";

    const time = document.createElement("span");
    time.className = "session-item-meta";
    time.textContent = formatTimeRange(session.started_at, session.ended_at);

    const duration = document.createElement("span");
    duration.className = "session-item-meta";
    duration.textContent = formatDuration(session.duration_sec);

    footer.append(time, duration);
    button.append(header, apps, footer);
    dom.sessionList.append(button);
  }
}

async function handleSessionSelect(sessionId) {
  state.selectedSessionId = sessionId;
  applyFilters();
  await loadSessionDetail(sessionId);
}

async function loadSessionDetail(sessionId) {
  try {
    state.selectedDetail = await api.getSessionDetail(sessionId);
    renderDetail();
  } catch (error) {
    state.selectedDetail = null;
    clearDetail();
    showBanner(getErrorMessage(error), "error");
  }
}

function clearDetail() {
  dom.detailCard.classList.add("hidden");
  dom.detailEmpty.classList.remove("hidden");
  dom.openCorrectionButton.disabled = true;
}

function renderDetail() {
  const detail = state.selectedDetail;
  if (!detail) {
    clearDetail();
    return;
  }

  const activeLabel = detail.labels.find((item) => item.is_active) || detail.labels[0] || null;
  const meta = getCategoryMeta(activeLabel?.category_id);

  dom.detailEmpty.classList.add("hidden");
  dom.detailCard.classList.remove("hidden");
  dom.openCorrectionButton.disabled = state.runtimeMode.isDemo;

  dom.detailCategoryBadge.textContent = meta.label;
  dom.detailCategoryBadge.style.background = meta.soft;
  dom.detailCategoryBadge.style.color = meta.accent;
  dom.detailDuration.textContent = formatDuration(detail.session.duration_sec);
  dom.detailLabel.textContent = getDisplayLabel({
    label_name: activeLabel?.label_name,
    category_id: activeLabel?.category_id,
  });
  renderAppList(dom.detailApps, detail.session.apps || []);
  dom.detailWindowTitle.textContent = detail.session.window_title || "暂无窗口标题";
  dom.detailRange.textContent = formatTimeRange(detail.session.started_at, detail.session.ended_at);
  dom.detailScene.textContent = detail.session.candidate_scene || "unknown";
  dom.detailSource.textContent = `${detail.session.primary_source} · 置信度 ${detail.session.source_confidence ?? "-"}`;
  dom.detailRawCount.textContent = String(detail.raw_event_ids?.length || 0);

  renderInterventions(detail.interventions || []);
}

function renderInterventions(interventions) {
  dom.detailInterventions.innerHTML = "";

  if (!interventions.length) {
    dom.detailInterventions.append(createEmptyState("当前会话还没有修正或提醒历史。"));
    return;
  }

  for (const item of interventions) {
    const row = document.createElement("article");
    row.className = "intervention-item";

    const title = document.createElement("p");
    title.innerHTML = `<strong>${item.intervention_type}</strong> · ${item.actor}`;

    const reason = document.createElement("p");
    reason.textContent = item.trigger_reason || "无触发原因";

    const time = document.createElement("p");
    time.className = "muted";
    time.textContent = new Date(item.triggered_at).toLocaleString("zh-CN");

    row.append(title, reason, time);
    dom.detailInterventions.append(row);
  }
}

function openCorrectionModal() {
  const activeLabel = state.selectedDetail?.labels.find((item) => item.is_active) || null;
  const categoryId = activeLabel?.category_id || "unknown";
  dom.categorySelect.value = categoryId;
  dom.labelInput.value = activeLabel?.label_name || getCategoryMeta(categoryId).label;
  dom.reasonInput.value = "用户手动修正";
  dom.correctionModal.classList.remove("hidden");
  dom.correctionModal.setAttribute("aria-hidden", "false");
}

function closeCorrectionModal() {
  dom.correctionModal.classList.add("hidden");
  dom.correctionModal.setAttribute("aria-hidden", "true");
  dom.openCorrectionButton.focus();
}

async function submitCorrection() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持写入标签修正。", "info");
    return;
  }

  if (!state.selectedSessionId) {
    return;
  }

  const changes = {
    replace_category: dom.categorySelect.value,
    replace_label: dom.labelInput.value.trim() || getCategoryMeta(dom.categorySelect.value).label,
    reason: dom.reasonInput.value.trim() || "用户手动修正",
  };

  let token = api.getToken();
  if (!token) {
    token = window.prompt("请输入 data/.local_token 中的本地 Token，用于写入标签修正：", "") || "";
    token = api.setToken(token);
    if (!token) {
      showBanner("标签修正已取消：未提供本地 Token。", "info");
      return;
    }
  }

  try {
    await api.updateSessionLabels(state.selectedSessionId, changes, token);
    closeCorrectionModal();
    showBanner("标签已更新，正在刷新当前日期数据。", "info");
    await refreshDashboard({ keepSelection: state.selectedSessionId });
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
    }
    showBanner(getErrorMessage(error), "error");
  }
}

function createEmptyState(message) {
  const element = document.createElement("div");
  element.className = "empty-state";
  element.textContent = message;
  return element;
}

function getErrorMessage(error) {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "发生了未知错误，请稍后重试。";
}

// ── 视图切换 ──

function switchView(view) {
  state.activeView = view;

  // 更新导航高亮
  document.querySelectorAll(".nav .nav-item").forEach(btn => btn.classList.remove("is-active"));
  if (view === "stats" && dom.navStats) {
    dom.navStats.classList.add("is-active");
  } else {
    const todayNav = document.querySelector(".nav .nav-item:first-child");
    if (todayNav) todayNav.classList.add("is-active");
  }

  // 切换面板可见性
  // "today" 视图包含：topbar, hero, timeline panel, stats-grid panel, content-grid
  // "stats" 视图包含：statsView
  const todayPanels = document.querySelectorAll(".content > .topbar, .content > .hero, .content > .panel:not(#statsView), .content > .content-grid, .content > .notice");
  const statsPanel = dom.statsView;

  if (view === "stats") {
    todayPanels.forEach(el => el.classList.add("hidden"));
    if (statsPanel) statsPanel.classList.remove("hidden");
    loadStatsView();
  } else {
    todayPanels.forEach(el => el.classList.remove("hidden"));
    if (statsPanel) statsPanel.classList.add("hidden");
  }
}

async function loadStatsView() {
  const days = state.statsRangeDays;
  const end = new Date();
  const start = new Date();
  start.setDate(start.getDate() - days + 1);

  const range = {
    start: `${start.getFullYear()}-${String(start.getMonth() + 1).padStart(2, "0")}-${String(start.getDate()).padStart(2, "0")}T00:00:00`,
    end: `${end.getFullYear()}-${String(end.getMonth() + 1).padStart(2, "0")}-${String(end.getDate()).padStart(2, "0")}T23:59:59`,
  };

  try {
    const [byDay, byApp, byCat] = await Promise.all([
      api.getStats(range, { groupBy: "day" }),
      api.getStats(range, { groupBy: "app", topN: 10 }),
      api.getStats(range, { groupBy: "category" }),
    ]);

    renderStatsTable(dom.statsByDayTable, byDay.items || [], "day");
    renderStatsTable(dom.statsByAppTable, byApp.items || [], "app");
    renderStatsTable(dom.statsByCategoryTable, byCat.items || [], "category");
  } catch (error) {
    showBanner(getErrorMessage(error), "error");
  }
}

function renderStatsTable(tableEl, items, type) {
  if (!tableEl) return;
  const tbody = tableEl.querySelector("tbody");
  tbody.innerHTML = "";

  if (!items.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 3;
    td.textContent = "暂无数据";
    td.style.textAlign = "center";
    td.style.color = "#9ca3af";
    tr.append(td);
    tbody.append(tr);
    return;
  }

  // 按日期排序（day 模式按日期正序）
  if (type === "day") {
    items.sort((a, b) => (a.group > b.group ? 1 : -1));
  }

  for (const item of items) {
    const tr = document.createElement("tr");

    const tdGroup = document.createElement("td");
    if (type === "category") {
      tdGroup.textContent = getCategoryMeta(item.group).label;
    } else {
      tdGroup.textContent = item.group || "未知";
    }

    const tdDuration = document.createElement("td");
    tdDuration.textContent = formatDuration(item.duration_sec);

    const tdCount = document.createElement("td");
    tdCount.textContent = `${item.session_count} 个`;

    tr.append(tdGroup, tdDuration, tdCount);
    tbody.append(tr);
  }
}

