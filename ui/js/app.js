import { ApiError, createScreenTrackerApi, resolveRuntimeMode } from "./api.js";
import { deriveCollectorStatus } from "./backend-status.js";
import { SHORT_SESSION_DEMO_DATE_KEY } from "./demo-short-sessions.js";
import { buildLocalTokenDialogCopy, LOCAL_UI_ENTRY_URL } from "./local-auth.js";
import {
  buildReminderDebugRequest,
  buildReminderDebugSessionOptions,
  getReminderDebugTypeOptions,
  shouldShowReminderDebugLab,
} from "./reminder-debug.js";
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
  reminderConfig: null,
  pendingReminderLevel: "",
  aiPerceptionConfig: null,
  pendingAiPerception: null,
  aiPerceptionConfirmations: {},
  aiPerceptionConsents: [],
  aiPerceptionAudit: [],
  aiPerceptionPreview: null,
};

const REMINDER_LEVEL_META = {
  loose: {
    label: "宽松",
    description: "尽量少打断，更适合先观察自己的真实节奏。",
    accentClass: "is-loose",
  },
  standard: {
    label: "标准",
    description: "提醒频率与干扰度保持平衡，适合作为默认档位。",
    accentClass: "is-standard",
  },
  strict: {
    label: "严格",
    description: "更主动地提醒偏航，适合想更快发现跑偏的时候使用。",
    accentClass: "is-strict",
  },
};

const REMINDER_TYPE_META = {
  drift_reminder: {
    label: "娱乐偏航提醒",
    hint: "达到阈值时会尝试发送系统 Toast。",
  },
  project_assign_prompt: {
    label: "项目归属提醒",
    hint: "当前为预设保留项，待项目归属链路接通后生效。",
  },
};

const AI_PERCEPTION_TIER_META = {
  layer_1: {
    label: "Layer 1 · 基础感知",
    description: "app_name、activity_state、candidate_scene、duration_sec",
  },
  layer_2: {
    label: "Layer 2 · 场景理解（推荐）",
    description: "Layer 1 全部 + window_title、url",
  },
  layer_3: {
    label: "Layer 3 · 深度感知",
    description: "Layer 2 全部 + PerceptionSequenceView、context_fragments（可独立授权）",
  },
};

const AI_PERCEPTION_REASON_META = {
  provider_changed: "provider 已变更，需要重新确认授权。",
  tier_changed: "授权层级已变更，需要重新确认授权。",
  context_scope_changed: "context 授权范围已变更，需要重新确认授权。",
  consent_version_changed: "授权文案版本已更新，需要重新确认授权。",
  cloud_disabled: "云端 AI 感知当前已关闭。",
  consent_required: "当前边界尚未完成授权确认。",
  history_before_consent: "这是 consent 生效前的历史会话，当前不可出站。",
  blacklisted_app_segment: "该段会话不可出站。",
};

const AI_PERCEPTION_ACTION_META = {
  settings_updated: "设置变更",
  consent_submitted: "授权确认",
  preview_evaluated: "本地预览",
};

const VIEW_SCOPES = ["today", "stats", "settings"];
const dom = {};
let localTokenRequestResolver = null;
let localTokenReturnFocus = null;

document.addEventListener("DOMContentLoaded", () => {
  bindDom();
  populateCategoryOptions();
  bindEvents();
  applyTimelineStrategyState();
  applyComparisonBadge();
  renderDateHeader();
  applyModeNotice();
  renderReminderDebugLab();
  switchView(state.activeView);
  refreshDashboard();
  setupReminderPolling();
});

function bindDom() {
  Object.assign(dom, {
    navToday: document.querySelector("#navToday"),
    navStats: document.querySelector("#navStats"),
    navSettings: document.querySelector("#navSettings"),
    statsView: document.querySelector("#statsView"),
    settingsView: document.querySelector("#settingsView"),
    reminderArea: document.querySelector("#reminderArea"),
    statsRange7: document.querySelector("#statsRange7"),
    statsRange30: document.querySelector("#statsRange30"),
    statsByDayTable: document.querySelector("#statsByDayTable"),
    statsByAppTable: document.querySelector("#statsByAppTable"),
    statsByCategoryTable: document.querySelector("#statsByCategoryTable"),
    reminderSettingsSummary: document.querySelector("#reminderSettingsSummary"),
    reminderLevelCards: document.querySelector("#reminderLevelCards"),
    reloadReminderSettingsButton: document.querySelector("#reloadReminderSettingsButton"),
    saveReminderSettingsButton: document.querySelector("#saveReminderSettingsButton"),
    clearReminderTokenButton: document.querySelector("#clearReminderTokenButton"),
    aiPerceptionSection: document.querySelector("#aiPerceptionSection"),
    aiPerceptionSummary: document.querySelector("#aiPerceptionSummary"),
    reloadAiPerceptionSettingsButton: document.querySelector("#reloadAiPerceptionSettingsButton"),
    saveAiPerceptionSettingsButton: document.querySelector("#saveAiPerceptionSettingsButton"),
    aiPerceptionCloudEnabled: document.querySelector("#aiPerceptionCloudEnabled"),
    aiPerceptionProviderSelect: document.querySelector("#aiPerceptionProviderSelect"),
    aiPerceptionProviderHint: document.querySelector("#aiPerceptionProviderHint"),
    aiPerceptionTierSelect: document.querySelector("#aiPerceptionTierSelect"),
    aiPerceptionContextEnabled: document.querySelector("#aiPerceptionContextEnabled"),
    aiPerceptionConsentPanel: document.querySelector("#aiPerceptionConsentPanel"),
    aiPerceptionConsentStatus: document.querySelector("#aiPerceptionConsentStatus"),
    aiPerceptionNoticeList: document.querySelector("#aiPerceptionNoticeList"),
    submitAiPerceptionConsentButton: document.querySelector("#submitAiPerceptionConsentButton"),
    aiPerceptionConsentHistory: document.querySelector("#aiPerceptionConsentHistory"),
    aiPerceptionSessionSelect: document.querySelector("#aiPerceptionSessionSelect"),
    previewAiPerceptionButton: document.querySelector("#previewAiPerceptionButton"),
    aiPerceptionPreviewResult: document.querySelector("#aiPerceptionPreviewResult"),
    aiPerceptionAuditHistory: document.querySelector("#aiPerceptionAuditHistory"),
    reminderDebugLab: document.querySelector("#reminderDebugLab"),
    reminderDebugSessionSelect: document.querySelector("#reminderDebugSessionSelect"),
    reminderDebugTypeSelect: document.querySelector("#reminderDebugTypeSelect"),
    reminderDebugReasonInput: document.querySelector("#reminderDebugReasonInput"),
    reminderDebugHint: document.querySelector("#reminderDebugHint"),
    triggerReminderDebugButton: document.querySelector("#triggerReminderDebugButton"),
    refreshReminderListButton: document.querySelector("#refreshReminderListButton"),
    pageTitle: document.querySelector("#pageTitle"),
    pageSubtitle: document.querySelector("#pageSubtitle"),
    comparisonBadge: document.querySelector("#comparisonBadge"),
    prevDayButton: document.querySelector("#prevDayButton"),
    nextDayButton: document.querySelector("#nextDayButton"),
    todayButton: document.querySelector("#todayButton"),
    refreshButton: document.querySelector("#refreshButton"),
    healthStatus: document.querySelector("#healthStatus"),
    collectorStatus: document.querySelector("#collectorStatus"),
    collectorControls: document.querySelector("#collectorControls"),
    startCollectorButton: document.querySelector("#startCollectorButton"),
    pauseCollectorButton: document.querySelector("#pauseCollectorButton"),
    stopDaemonButton: document.querySelector("#stopDaemonButton"),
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
    localTokenModal: document.querySelector("#localTokenModal"),
    localTokenForm: document.querySelector("#localTokenForm"),
    localTokenModalTitle: document.querySelector("#localTokenModalTitle"),
    localTokenModalDescription: document.querySelector("#localTokenModalDescription"),
    localTokenHelpList: document.querySelector("#localTokenHelpList"),
    localTokenFieldLabel: document.querySelector("#localTokenFieldLabel"),
    localTokenInput: document.querySelector("#localTokenInput"),
    localTokenCancelButton: document.querySelector("#localTokenCancelButton"),
    localTokenCloseButton: document.querySelector("#closeLocalTokenModalButton"),
    localTokenSubmitButton: document.querySelector("#localTokenSubmitButton"),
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
    clearSavedLocalToken();
  });

  if (dom.clearReminderTokenButton) {
    dom.clearReminderTokenButton.addEventListener("click", () => {
      clearSavedLocalToken();
    });
  }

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

  if (dom.localTokenModal) {
    dom.localTokenModal.addEventListener("click", (event) => {
      if (event.target === dom.localTokenModal) {
        settleLocalTokenRequest("");
      }
    });
  }

  if (dom.localTokenCloseButton) {
    dom.localTokenCloseButton.addEventListener("click", () => {
      settleLocalTokenRequest("");
    });
  }

  if (dom.localTokenCancelButton) {
    dom.localTokenCancelButton.addEventListener("click", () => {
      settleLocalTokenRequest("");
    });
  }

  if (dom.localTokenForm) {
    dom.localTokenForm.addEventListener("submit", (event) => {
      event.preventDefault();
      settleLocalTokenRequest(dom.localTokenInput.value);
    });
  }

  dom.correctionForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await submitCorrection();
  });

  if (dom.navToday) {
    dom.navToday.addEventListener("click", () => switchView("today"));
  }
  if (dom.navStats) {
    dom.navStats.addEventListener("click", () => switchView("stats"));
  }
  if (dom.navSettings) {
    dom.navSettings.addEventListener("click", () => switchView("settings"));
  }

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

  if (dom.reloadReminderSettingsButton) {
    dom.reloadReminderSettingsButton.addEventListener("click", () => {
      loadReminderSettings({ force: true });
    });
  }
  if (dom.saveReminderSettingsButton) {
    dom.saveReminderSettingsButton.addEventListener("click", () => {
      saveReminderSettings();
    });
  }
  if (dom.triggerReminderDebugButton) {
    dom.triggerReminderDebugButton.addEventListener("click", () => {
      triggerReminderDebug();
    });
  }
  if (dom.reloadAiPerceptionSettingsButton) {
    dom.reloadAiPerceptionSettingsButton.addEventListener("click", () => {
      loadAiPerceptionSettings({ force: true });
    });
  }
  if (dom.saveAiPerceptionSettingsButton) {
    dom.saveAiPerceptionSettingsButton.addEventListener("click", () => {
      saveAiPerceptionSettings();
    });
  }
  if (dom.submitAiPerceptionConsentButton) {
    dom.submitAiPerceptionConsentButton.addEventListener("click", () => {
      submitAiPerceptionConsent();
    });
  }
  if (dom.previewAiPerceptionButton) {
    dom.previewAiPerceptionButton.addEventListener("click", () => {
      previewAiPerception();
    });
  }
  for (const element of [
    dom.aiPerceptionCloudEnabled,
    dom.aiPerceptionProviderSelect,
    dom.aiPerceptionTierSelect,
    dom.aiPerceptionContextEnabled,
  ]) {
    element?.addEventListener("change", () => {
      state.pendingAiPerception = readAiPerceptionFormState();
      resetAiPerceptionConfirmations();
      state.aiPerceptionPreview = null;
      renderAiPerceptionPreview();
      renderAiPerceptionSettings();
    });
  }
  if (dom.aiPerceptionNoticeList) {
    dom.aiPerceptionNoticeList.addEventListener("change", (event) => {
      const target = event.target;
      if (!(target instanceof HTMLInputElement) || target.type !== "checkbox") {
        return;
      }
      const confirmationId = target.dataset.confirmationId || "";
      if (!confirmationId) {
        return;
      }
      state.aiPerceptionConfirmations = {
        ...state.aiPerceptionConfirmations,
        [confirmationId]: target.checked,
      };
      setAiPerceptionLoading(false);
    });
  }
  if (dom.refreshReminderListButton) {
    dom.refreshReminderListButton.addEventListener("click", async () => {
      await loadReminders({ force: true });
      showBanner("已刷新今日提醒列表。", "info");
    });
  }
  if (dom.reminderDebugTypeSelect) {
    dom.reminderDebugTypeSelect.addEventListener("change", () => {
      updateReminderDebugHint();
    });
  }

  dom.searchInput.addEventListener("input", (event) => {
    state.searchQuery = event.target.value.trim().toLowerCase();
    applyFilters();
  });

  dom.filterSelect.addEventListener("change", (event) => {
    state.filterCategory = event.target.value;
    applyFilters();
  });

  if (dom.startCollectorButton) {
    dom.startCollectorButton.addEventListener("click", () => handleCollectorAction("start"));
  }
  if (dom.pauseCollectorButton) {
    dom.pauseCollectorButton.addEventListener("click", () => handleCollectorAction("pause"));
  }
  if (dom.stopDaemonButton) {
    dom.stopDaemonButton.addEventListener("click", () => handleCollectorAction("stop"));
  }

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
      const filterElement = document.createElement("option");
      filterElement.value = option.id;
      filterElement.textContent = option.label;
      dom.filterSelect.append(filterElement);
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
    ? `${formatDaySubtitle(state.dateKey)} · 固定演示日期`
    : `${formatDaySubtitle(state.dateKey)} · ${isToday(state.dateKey) ? "今日行为时间线" : "历史行为回顾"}`;
  dom.todayButton.disabled = state.runtimeMode.isDemo || isToday(state.dateKey);
}

function applyModeNotice() {
  if (window.location.protocol === "file:") {
    showModeNotice(`当前页面是通过 file:// 打开的。由于后端未启用 CORS，请改用 ${LOCAL_UI_ENTRY_URL} 访问。`);
    return;
  }
  if (window.location.hostname === "localhost") {
    showModeNotice(`当前通过 localhost 访问。为避免和 127.0.0.1 分成两个浏览器站点，建议固定使用 ${LOCAL_UI_ENTRY_URL}。`);
    return;
  }
  if (state.runtimeMode.isDemo) {
    showModeNotice("当前正在查看短会话演示数据，日期固定为 2026-04-11，适合比较时间线展示策略。");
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

function setReminderSettingsLoading(loading) {
  if (dom.reloadReminderSettingsButton) {
    dom.reloadReminderSettingsButton.disabled = loading;
  }
  if (dom.saveReminderSettingsButton) {
    const unchanged = !state.reminderConfig || state.pendingReminderLevel === state.reminderConfig.active_level;
    dom.saveReminderSettingsButton.disabled = loading || state.runtimeMode.isDemo || unchanged;
  }
  if (dom.triggerReminderDebugButton) {
    const missingSession = !dom.reminderDebugSessionSelect?.value;
    dom.triggerReminderDebugButton.disabled = loading || state.runtimeMode.isDemo || missingSession;
  }
  if (dom.refreshReminderListButton) {
    dom.refreshReminderListButton.disabled = loading || state.runtimeMode.isDemo;
  }
}

function setAiPerceptionLoading(loading) {
  const unchanged = JSON.stringify(state.pendingAiPerception || {}) === JSON.stringify(buildAiPerceptionPendingState(state.aiPerceptionConfig));
  if (dom.reloadAiPerceptionSettingsButton) {
    dom.reloadAiPerceptionSettingsButton.disabled = loading;
  }
  if (dom.saveAiPerceptionSettingsButton) {
    dom.saveAiPerceptionSettingsButton.disabled = loading || state.runtimeMode.isDemo || !state.pendingAiPerception || unchanged;
  }
  if (dom.submitAiPerceptionConsentButton) {
    const missingConfig = !state.aiPerceptionConfig || !state.pendingAiPerception || !state.pendingAiPerception.cloud_enabled;
    dom.submitAiPerceptionConsentButton.disabled =
      loading || state.runtimeMode.isDemo || missingConfig || !hasAllAiPerceptionConfirmationsChecked();
  }
  if (dom.previewAiPerceptionButton) {
    const missingSession = !dom.aiPerceptionSessionSelect?.value;
    dom.previewAiPerceptionButton.disabled = loading || state.runtimeMode.isDemo || missingSession;
  }
}

function buildAiPerceptionConfirmations(notices, current = {}) {
  const nextState = {};
  for (const notice of notices || []) {
    nextState[notice.id] = Boolean(current[notice.id]);
  }
  return nextState;
}

function resetAiPerceptionConfirmations() {
  state.aiPerceptionConfirmations = buildAiPerceptionConfirmations(
    state.aiPerceptionConfig?.notice_requirements || [],
  );
}

function hasAllAiPerceptionConfirmationsChecked() {
  const noticeIds = (state.aiPerceptionConfig?.notice_requirements || []).map((item) => item.id);
  if (!noticeIds.length) {
    return false;
  }
  // Must have a tier selected (from tier options or settings) and all confirmations checked
  const hasTier = Boolean(state.pendingAiPerception?.selected_tier);
  return hasTier && noticeIds.every((id) => state.aiPerceptionConfirmations[id]);
}

function getAiPerceptionReasonLabel(reason, fallback = "未说明原因") {
  if (!reason) {
    return fallback;
  }
  return AI_PERCEPTION_REASON_META[reason] || reason;
}

function getAiPerceptionActionLabel(actionType) {
  if (!actionType) {
    return "未知动作";
  }
  return AI_PERCEPTION_ACTION_META[actionType] || actionType;
}

function getAiPerceptionProvider(providerId) {
  return (state.aiPerceptionConfig?.providers || []).find((item) => item.provider_id === providerId) || null;
}

function getAiPerceptionProviderLabel(providerId) {
  return getAiPerceptionProvider(providerId)?.display_name || providerId || "未选择";
}

function getAiPerceptionPreviewFeedback(preview) {
  if (preview.allowed) {
    return {
      tone: "info",
      message: "AI 感知预览已生成，可检查 canonical envelope（user_payload + operational_metadata）。",
    };
  }
  if (preview.block_reason === "blacklisted_app_segment") {
    return {
      tone: "error",
      message: "该段会话不可出站。",
    };
  }
  const failCloseMsg = preview.preview_metadata?.fail_close_message;
  return {
    tone: "error",
    message: failCloseMsg || `该会话当前不可出站：${getAiPerceptionReasonLabel(preview.block_reason)}`,
  };
}

async function refreshDashboard({ keepSelection = state.selectedSessionId } = {}) {
  if (state.runtimeMode.isDemo) {
    state.dateKey = SHORT_SESSION_DEMO_DATE_KEY;
  }
  renderDateHeader();
  hideBanner();
  await refreshHealth();
  await loadDayData(keepSelection);
  if (state.activeView === "today") {
    await loadReminders({ force: true });
  }
}

async function refreshHealth() {
  try {
    const [health, collector] = await Promise.all([
      api.health(),
      state.runtimeMode.isDemo ? Promise.resolve(null) : api.getCollectorStatus()
    ]);

    if (state.runtimeMode.isDemo) {
      dom.healthStatus.textContent = "演示模式";
      dom.healthStatus.className = "status-pill is-demo";
      dom.collectorStatus.textContent = "演示数据";
      dom.collectorStatus.className = "status-pill is-demo";
      dom.collectorControls.classList.add("hidden");
      return;
    }

    dom.healthStatus.textContent = "后端在线";
    dom.healthStatus.className = "status-pill is-online";

    const collectorStatus = deriveCollectorStatus(collector);
    dom.collectorStatus.textContent = collectorStatus.label;
    dom.collectorStatus.className = collectorStatus.className;

    // 更新按钮显示
    dom.collectorControls.classList.remove("hidden");
    const isRunning = collector?.daemon_running && collector?.is_collecting;
    const isPaused = collector?.daemon_running && !collector?.is_collecting;
    const isStopped = !collector?.daemon_running;

    dom.startCollectorButton.classList.toggle("hidden", isRunning);
    dom.pauseCollectorButton.classList.toggle("hidden", isPaused || isStopped);
    dom.stopDaemonButton.classList.toggle("hidden", isStopped);

  } catch (err) {
    dom.healthStatus.textContent = "后端未连接";
    dom.healthStatus.className = "status-pill is-offline";
    dom.collectorStatus.textContent = "采集状态未知";
    dom.collectorStatus.className = "status-pill is-unknown";
    dom.collectorControls.classList.add("hidden");
  }
}

async function handleCollectorAction(action) {
  if (state.runtimeMode.isDemo) return;

  try {
    const token = await ensureLocalToken("collector_control", "操作已取消：未提供本地 Token。");
    if (!token) return;

    if (action === "start") {
      // 开启采集逻辑
      const status = await api.getCollectorStatus();
      const needsLaunch = !status.daemon_running;
      await api.startCollector(needsLaunch, token);
      showBanner(needsLaunch ? "正在启动守护进程并开启采集..." : "已开启采集。", "info");
    } else if (action === "pause") {
      // 仅暂停
      await api.stopCollector(false, token);
      showBanner("采集已暂停（空转中）。", "info");
    } else if (action === "stop") {
      // 彻底关闭进程
      if (confirm("确定要关闭后台守护程序吗？关闭后将停止记录，直到下次手动开启。")) {
        await api.stopCollector(true, token);
        showBanner("已发出停止请求，由于心跳周期，状态可能几秒后更新。", "info");
      }
    }
    await refreshHealth();
  } catch (error) {
    showBanner(getErrorMessage(error), "error");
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
    renderReminderDebugLab();
    populateAiPerceptionSessionOptions();
    renderAiPerceptionSettings();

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
    renderReminderDebugLab();
    populateAiPerceptionSessionOptions();
    renderAiPerceptionSettings();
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

function applyFilters() {
  const filteredSessions = state.sessions.filter((session) => {
    if (state.filterCategory && session.category !== state.filterCategory) {
      return false;
    }
    if (state.searchQuery) {
      const query = state.searchQuery;
      const labelMatch = getDisplayLabel(session).toLowerCase().includes(query);
      const appMatch = (session.apps || []).some((appName) => {
        const displayMeta = getAppDisplayMeta(appName);
        return String(appName || "").toLowerCase().includes(query)
          || displayMeta.label.toLowerCase().includes(query);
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

function clearSavedLocalToken() {
  api.clearToken();
  syncLocalTokenUi();
  showBanner("已清除当前浏览器中保存的 Token。", "info");
}

function syncLocalTokenUi() {
  if (state.reminderConfig) {
    renderReminderSettingsSummary();
  }
  if (state.aiPerceptionConfig) {
    renderAiPerceptionSettings();
  }
}

function openLocalTokenModal(actionKey) {
  if (!dom.localTokenModal) {
    return Promise.resolve("");
  }

  const copy = buildLocalTokenDialogCopy(actionKey);
  dom.localTokenModalTitle.textContent = copy.title;
  dom.localTokenModalDescription.textContent = copy.description;
  dom.localTokenFieldLabel.textContent = copy.fieldLabel;
  dom.localTokenInput.placeholder = copy.placeholder;
  dom.localTokenInput.value = "";
  dom.localTokenSubmitButton.textContent = copy.submitLabel;
  dom.localTokenHelpList.innerHTML = "";

  for (const item of copy.helpItems) {
    const line = document.createElement("li");
    line.textContent = item;
    dom.localTokenHelpList.append(line);
  }

  localTokenReturnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  dom.localTokenModal.classList.remove("hidden");
  dom.localTokenModal.setAttribute("aria-hidden", "false");
  window.setTimeout(() => {
    dom.localTokenInput.focus();
    dom.localTokenInput.select();
  }, 0);

  return new Promise((resolve) => {
    localTokenRequestResolver = resolve;
  });
}

function settleLocalTokenRequest(value) {
  if (!dom.localTokenModal || !localTokenRequestResolver) {
    return;
  }

  const resolver = localTokenRequestResolver;
  localTokenRequestResolver = null;
  const nextValue = String(value || "").trim();

  dom.localTokenModal.classList.add("hidden");
  dom.localTokenModal.setAttribute("aria-hidden", "true");

  const focusTarget = localTokenReturnFocus;
  localTokenReturnFocus = null;
  if (focusTarget?.focus) {
    focusTarget.focus();
  }

  resolver(nextValue);
}

async function ensureLocalToken(actionKey, cancelMessage) {
  let token = api.getToken();
  if (token) {
    return token;
  }

  token = await openLocalTokenModal(actionKey);
  token = api.setToken(token);
  syncLocalTokenUi();
  if (!token) {
    showBanner(cancelMessage, "info");
    return "";
  }
  return token;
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

  const token = await ensureLocalToken("label_correction", "标签修正已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  try {
    await api.updateSessionLabels(state.selectedSessionId, changes, token);
    closeCorrectionModal();
    showBanner("标签已更新，正在刷新当前日期数据。", "info");
    await refreshDashboard({ keepSelection: state.selectedSessionId });
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  }
}

function getReminderLevelMeta(levelName) {
  return REMINDER_LEVEL_META[levelName] || {
    label: levelName,
    description: "未命名档位",
    accentClass: "is-standard",
  };
}

function getReminderTypeMeta(type) {
  return REMINDER_TYPE_META[type] || {
    label: type,
    hint: "",
  };
}

function updateReminderDebugHint() {
  if (!dom.reminderDebugHint || !dom.reminderDebugTypeSelect) {
    return;
  }

  const selectedType = getReminderDebugTypeOptions().find(
    (item) => item.id === dom.reminderDebugTypeSelect.value,
  );

  dom.reminderDebugHint.textContent = selectedType
    ? selectedType.description
    : "选择提醒类型后，这里会显示触发说明。";
}

function renderReminderDebugLab() {
  if (!dom.reminderDebugLab) {
    return;
  }

  const visible = shouldShowReminderDebugLab(state.runtimeMode);
  dom.reminderDebugLab.classList.toggle("hidden", !visible);
  if (!visible) {
    return;
  }

  if (dom.reminderDebugTypeSelect) {
    const previousType = dom.reminderDebugTypeSelect.value;
    dom.reminderDebugTypeSelect.innerHTML = "";
    for (const option of getReminderDebugTypeOptions()) {
      const element = document.createElement("option");
      element.value = option.id;
      element.textContent = option.label;
      dom.reminderDebugTypeSelect.append(element);
    }
    dom.reminderDebugTypeSelect.value = previousType || getReminderDebugTypeOptions()[0]?.id || "";
  }

  if (dom.reminderDebugSessionSelect) {
    const previousSession = dom.reminderDebugSessionSelect.value;
    const options = buildReminderDebugSessionOptions(state.sessions);
    dom.reminderDebugSessionSelect.innerHTML = "";

    if (!options.length) {
      const empty = document.createElement("option");
      empty.value = "";
      empty.textContent = "当前日期还没有可用于调试的会话";
      dom.reminderDebugSessionSelect.append(empty);
      dom.reminderDebugSessionSelect.value = "";
      dom.reminderDebugSessionSelect.disabled = true;
    } else {
      for (const option of options) {
        const element = document.createElement("option");
        element.value = option.value;
        element.textContent = option.label;
        dom.reminderDebugSessionSelect.append(element);
      }
      dom.reminderDebugSessionSelect.disabled = false;
      dom.reminderDebugSessionSelect.value = options.some((item) => item.value === previousSession)
        ? previousSession
        : options[0].value;
    }
  }

  updateReminderDebugHint();
  setReminderSettingsLoading(false);
}

function formatReminderThreshold(reminderConfig) {
  if (!reminderConfig?.enabled) {
    return "已关闭";
  }
  return formatDuration(reminderConfig.threshold_sec || 0);
}

function renderReminderSettingsSummary() {
  if (!dom.reminderSettingsSummary) {
    return;
  }
  if (!state.reminderConfig) {
    dom.reminderSettingsSummary.innerHTML = "";
    dom.reminderSettingsSummary.append(createEmptyState("提醒配置尚未加载。"));
    return;
  }

  const activeLevel = state.reminderConfig.active_level;
  const pendingLevel = state.pendingReminderLevel || activeLevel;
  const activeMeta = getReminderLevelMeta(activeLevel);
  const pendingMeta = getReminderLevelMeta(pendingLevel);
  const changed = activeLevel !== pendingLevel;
  const hasToken = Boolean(api.getToken());

  dom.reminderSettingsSummary.innerHTML = `
    <p class="settings-note-title">当前已生效档位</p>
    <div class="settings-level-pill ${activeMeta.accentClass}">${activeMeta.label}</div>
    <p class="muted">${activeMeta.description}</p>
    <div class="settings-summary-row">
      <span>待保存选择</span>
      <strong>${pendingMeta.label}</strong>
    </div>
    <div class="settings-summary-row">
      <span>状态</span>
      <strong>${changed ? "有未保存更改" : "已与后端同步"}</strong>
    </div>
    <div class="settings-summary-row">
      <span>本浏览器写入授权</span>
      <strong>${hasToken ? "已保存，可直接写入" : "首次保存时需输入 Token"}</strong>
    </div>
  `;
}

function createReminderLevelCard(levelName, levelConfig) {
  const meta = getReminderLevelMeta(levelName);
  const isSelected = levelName === state.pendingReminderLevel;
  const isActive = state.reminderConfig?.active_level === levelName;

  const card = document.createElement("article");
  card.className = `reminder-level-card ${meta.accentClass}`;
  if (isSelected) {
    card.classList.add("is-selected");
  }

  const header = document.createElement("div");
  header.className = "reminder-level-card-header";

  const titleWrap = document.createElement("div");

  const title = document.createElement("h3");
  title.textContent = meta.label;

  const desc = document.createElement("p");
  desc.className = "muted";
  desc.textContent = meta.description;

  titleWrap.append(title, desc);

  const badge = document.createElement("span");
  badge.className = "settings-level-pill";
  if (isActive) {
    badge.classList.add("is-active");
    badge.textContent = "当前生效";
  } else if (isSelected) {
    badge.textContent = "待保存";
  } else {
    badge.textContent = "可切换";
  }

  header.append(titleWrap, badge);

  const metrics = document.createElement("div");
  metrics.className = "reminder-level-metrics";

  for (const type of ["drift_reminder", "project_assign_prompt"]) {
    const item = document.createElement("div");
    item.className = "reminder-level-metric";

    const metricTitle = document.createElement("div");
    metricTitle.className = "reminder-level-metric-title";
    metricTitle.textContent = getReminderTypeMeta(type).label;

    const metricValue = document.createElement("div");
    metricValue.className = "reminder-level-metric-value";
    metricValue.textContent = formatReminderThreshold(levelConfig[type]);

    const metricHint = document.createElement("p");
    metricHint.className = "muted";
    metricHint.textContent = getReminderTypeMeta(type).hint;

    item.append(metricTitle, metricValue, metricHint);
    metrics.append(item);
  }

  const actions = document.createElement("div");
  actions.className = "reminder-level-card-actions";

  const selectButton = document.createElement("button");
  selectButton.type = "button";
  selectButton.className = isSelected ? "button" : "button button-secondary";
  selectButton.textContent = isSelected ? "已选中" : "选择此档";
  selectButton.disabled = isSelected;
  selectButton.addEventListener("click", () => {
    state.pendingReminderLevel = levelName;
    renderReminderSettings();
  });

  actions.append(selectButton);
  card.append(header, metrics, actions);
  return card;
}

function renderReminderSettings() {
  renderReminderSettingsSummary();

  if (!dom.reminderLevelCards) {
    return;
  }

  dom.reminderLevelCards.innerHTML = "";

  if (!state.reminderConfig?.levels) {
    dom.reminderLevelCards.append(createEmptyState("还没有可用的提醒档位配置。"));
    setReminderSettingsLoading(false);
    return;
  }

  for (const levelName of ["loose", "standard", "strict"]) {
    const levelConfig = state.reminderConfig.levels[levelName];
    if (!levelConfig) {
      continue;
    }
    dom.reminderLevelCards.append(createReminderLevelCard(levelName, levelConfig));
  }

  setReminderSettingsLoading(false);
}

async function loadReminderSettings({ force = false } = {}) {
  if (!dom.settingsView) {
    return;
  }
  if (!force && state.reminderConfig) {
    renderReminderSettings();
    return;
  }

  setReminderSettingsLoading(true);

  try {
    const config = await api.getReminderConfig();
    state.reminderConfig = config;
    state.pendingReminderLevel = config.active_level;
    renderReminderSettings();
  } catch (error) {
    state.reminderConfig = null;
    state.pendingReminderLevel = "";
    renderReminderSettings();
    showBanner(getErrorMessage(error), "error");
  } finally {
    setReminderSettingsLoading(false);
  }
}

async function saveReminderSettings() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持修改提醒设置。", "info");
    return;
  }
  if (!state.reminderConfig || !state.pendingReminderLevel) {
    return;
  }
  if (state.pendingReminderLevel === state.reminderConfig.active_level) {
    showBanner("当前档位已经与后端配置保持一致。", "info");
    return;
  }

  const token = await ensureLocalToken("reminder_settings", "提醒设置保存已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  setReminderSettingsLoading(true);

  try {
    const config = await api.updateReminderConfig(state.pendingReminderLevel, token);
    state.reminderConfig = config;
    state.pendingReminderLevel = config.active_level;
    renderReminderSettings();
    showBanner(`提醒档位已保存为「${getReminderLevelMeta(config.active_level).label}」。`, "info");
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  } finally {
    setReminderSettingsLoading(false);
  }
}

async function triggerReminderDebug() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持调试提醒。", "info");
    return;
  }

  const sessionId = dom.reminderDebugSessionSelect?.value || "";
  const interventionType = dom.reminderDebugTypeSelect?.value || "";
  if (!sessionId || !interventionType) {
    showBanner("请先选择一个会话和提醒类型。", "info");
    return;
  }

  const typeMeta = getReminderDebugTypeOptions().find((item) => item.id === interventionType);
  const payload = buildReminderDebugRequest({
    sessionId,
    interventionType,
    triggerReason: dom.reminderDebugReasonInput?.value || "",
    sendToast: Boolean(typeMeta?.defaultSendToast),
  });

  const token = await ensureLocalToken("reminder_debug", "调试提醒触发已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  setReminderSettingsLoading(true);

  try {
    await api.triggerReminderDebug(payload, token);
    await loadReminders({ force: true });
    if (dom.reminderDebugReasonInput) {
      dom.reminderDebugReasonInput.value = "";
    }
    showBanner("已生成调试提醒；如果你当前不在今日页，切回后也会直接看到最新提醒。", "info");
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  } finally {
    setReminderSettingsLoading(false);
  }
}

function buildAiPerceptionPendingState(config) {
  if (!config) {
    return {
      cloud_enabled: false,
      selected_provider_id: "official_cloud",
      selected_tier: "layer_1",
      context_enabled: false,
    };
  }

  return {
    cloud_enabled: Boolean(config.cloud_enabled),
    selected_provider_id: config.selected_provider_id,
    selected_tier: config.selected_tier,
    context_enabled: Boolean(config.context_enabled),
  };
}

function readAiPerceptionFormState() {
  const selectedTier = dom.aiPerceptionTierSelect?.value || "layer_1";
  return {
    cloud_enabled: dom.aiPerceptionCloudEnabled?.value === "true",
    selected_provider_id: dom.aiPerceptionProviderSelect?.value || "official_cloud",
    selected_tier: selectedTier,
    context_enabled: selectedTier === "layer_3" && dom.aiPerceptionContextEnabled?.value === "true",
  };
}

function populateAiPerceptionSessionOptions() {
  if (!dom.aiPerceptionSessionSelect) {
    return;
  }

  const previousValue = dom.aiPerceptionSessionSelect.value;
  dom.aiPerceptionSessionSelect.innerHTML = "";

  if (!state.sessions.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "当前日期没有可预览的会话";
    dom.aiPerceptionSessionSelect.append(option);
    dom.aiPerceptionSessionSelect.disabled = true;
    setAiPerceptionLoading(false);
    return;
  }

  for (const session of state.sessions) {
    const option = document.createElement("option");
    option.value = session.session_id;
    option.textContent = `${getDisplayLabel(session)} · ${formatTimeRange(session.started_at, session.ended_at)}`;
    dom.aiPerceptionSessionSelect.append(option);
  }

  dom.aiPerceptionSessionSelect.disabled = false;
  dom.aiPerceptionSessionSelect.value = state.sessions.some((item) => item.session_id === previousValue)
    ? previousValue
    : (state.selectedSessionId || state.sessions[0]?.session_id || "");
  setAiPerceptionLoading(false);
}

function renderAiPerceptionSummary() {
  if (!dom.aiPerceptionSummary) {
    return;
  }
  if (!state.aiPerceptionConfig || !state.pendingAiPerception) {
    dom.aiPerceptionSummary.innerHTML = "";
    dom.aiPerceptionSummary.append(createEmptyState("AI 感知设置尚未加载。"));
    return;
  }

  const pending = state.pendingAiPerception;
  const config = state.aiPerceptionConfig;
  const tierMeta = AI_PERCEPTION_TIER_META[pending.selected_tier] || AI_PERCEPTION_TIER_META.layer_1;
  const provider = (config.providers || []).find((item) => item.provider_id === pending.selected_provider_id);
  const latestConsent = config.latest_consent;
  const statusClass = config.consent_required ? "is-warning" : "is-active";
  const statusLabel = config.consent_required
    ? "待重新确认"
    : (config.active_consent ? "已具备可预览授权" : "未开启");

  dom.aiPerceptionSummary.innerHTML = `
    <p class="settings-note-title">当前 AI 感知状态</p>
    <span class="ai-perception-inline-status ${statusClass}">${statusLabel}</span>
    <p class="muted">${tierMeta.description}</p>
    <div class="settings-summary-row">
      <span>云端 AI 感知</span>
      <strong>${pending.cloud_enabled ? "开启" : "关闭"}</strong>
    </div>
    <div class="settings-summary-row">
      <span>Provider</span>
      <strong>${provider?.display_name || pending.selected_provider_id}</strong>
    </div>
    <div class="settings-summary-row">
      <span>当前层级</span>
      <strong>${tierMeta.label}</strong>
    </div>
    <div class="settings-summary-row">
      <span>context 独立授权</span>
      <strong>${pending.context_enabled ? "已授权" : "未授权"}</strong>
    </div>
    <div class="settings-summary-row">
      <span>最近 consent</span>
      <strong>${latestConsent ? latestConsent.consented_at : "暂无记录"}</strong>
    </div>
  `;
}

function renderAiPerceptionProviderOptions() {
  if (!dom.aiPerceptionProviderSelect || !state.aiPerceptionConfig) {
    return;
  }

  const selectedProviderId = state.pendingAiPerception?.selected_provider_id || state.aiPerceptionConfig.selected_provider_id;
  dom.aiPerceptionProviderSelect.innerHTML = "";
  for (const provider of state.aiPerceptionConfig.providers || []) {
    const option = document.createElement("option");
    option.value = provider.provider_id;
    option.textContent = provider.available
      ? provider.display_name
      : `${provider.display_name}（未开放）`;
    option.disabled = !provider.available;
    dom.aiPerceptionProviderSelect.append(option);
  }
  dom.aiPerceptionProviderSelect.value = selectedProviderId;
}

function renderAiPerceptionProviderHint() {
  if (!dom.aiPerceptionProviderHint || !state.pendingAiPerception) {
    return;
  }

  const provider = getAiPerceptionProvider(state.pendingAiPerception.selected_provider_id);
  if (!provider) {
    dom.aiPerceptionProviderHint.textContent = "当前 provider 信息尚未加载。";
    return;
  }

  if (!provider.available && provider.status_reason) {
    dom.aiPerceptionProviderHint.textContent = provider.status_reason;
    return;
  }

  if (state.pendingAiPerception.selected_tier === "layer_3") {
    dom.aiPerceptionProviderHint.textContent = "Layer 3 在 V1b 仅官方 provider 可用，第三方暂未开放。";
    return;
  }

  dom.aiPerceptionProviderHint.textContent = provider.status_reason || "当前 provider 用于本地授权边界预览与 canonical envelope 构建。";
}

function renderAiPerceptionNoticeList() {
  if (!dom.aiPerceptionNoticeList) {
    return;
  }

  dom.aiPerceptionNoticeList.innerHTML = "";
  const tierOptions = state.aiPerceptionConfig?.tier_options || [];
  const notices = state.aiPerceptionConfig?.notice_requirements || [];
  const selectedTier = state.pendingAiPerception?.selected_tier || "layer_2";
  const disabled = !state.pendingAiPerception?.cloud_enabled || state.runtimeMode.isDemo;

  // Render tier options
  if (tierOptions.length) {
    const tierSection = document.createElement("div");
    tierSection.className = "ai-perception-tier-options";

    for (const opt of tierOptions) {
      const item = document.createElement("article");
      item.className = `ai-perception-check-item${opt.tier === selectedTier ? " is-selected" : ""}`;

      const toggle = document.createElement("label");
      toggle.className = "ai-perception-check-toggle";

      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "ai_perception_tier_consent";
      radio.value = opt.tier;
      radio.checked = opt.tier === selectedTier;
      radio.disabled = disabled;

      radio.addEventListener("change", () => {
        if (radio.checked && state.pendingAiPerception) {
          state.pendingAiPerception.selected_tier = opt.tier;
          if (dom.aiPerceptionTierSelect) {
            dom.aiPerceptionTierSelect.value = opt.tier;
          }
          if (dom.aiPerceptionContextEnabled) {
            dom.aiPerceptionContextEnabled.disabled = opt.tier !== "layer_3";
          }
          renderAiPerceptionNoticeList();
        }
      });

      const copy = document.createElement("div");
      copy.className = "ai-perception-check-copy";

      const title = document.createElement("strong");
      title.textContent = opt.label + (opt.recommended ? " ★" : "");

      const desc = document.createElement("p");
      desc.className = "muted";
      desc.textContent = opt.description;

      copy.append(title, desc);
      toggle.append(radio, copy);
      item.append(toggle);
      tierSection.append(item);
    }

    dom.aiPerceptionNoticeList.append(tierSection);
  }

  // Render single confirmation: no_local_storage
  for (const notice of notices) {
    const item = document.createElement("article");
    item.className = "ai-perception-check-item";

    const toggle = document.createElement("label");
    toggle.className = "ai-perception-check-toggle";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.dataset.confirmationId = notice.id;
    checkbox.checked = Boolean(state.aiPerceptionConfirmations[notice.id]);
    checkbox.disabled = disabled;

    checkbox.addEventListener("change", () => {
      state.aiPerceptionConfirmations[notice.id] = checkbox.checked;
      updateAiPerceptionButtonStates();
    });

    const copy = document.createElement("div");
    copy.className = "ai-perception-check-copy";

    const title = document.createElement("strong");
    title.textContent = notice.title;

    const desc = document.createElement("p");
    desc.className = "muted";
    desc.textContent = notice.description;

    copy.append(title, desc);
    toggle.append(checkbox, copy);
    item.append(toggle);
    dom.aiPerceptionNoticeList.append(item);
  }

  if (!tierOptions.length && !notices.length) {
    dom.aiPerceptionNoticeList.append(createEmptyState("当前没有可展示的 consent 告知项。"));
  }

  updateAiPerceptionButtonStates();
}

function renderAiPerceptionHistory(container, items, emptyMessage, formatter) {
  if (!container) {
    return;
  }
  container.innerHTML = "";

  if (!items.length) {
    container.append(createEmptyState(emptyMessage));
    return;
  }

  for (const item of items) {
    const card = document.createElement("article");
    card.className = "ai-perception-history-item";
    const lines = formatter(item);
    for (const line of lines) {
      const element = document.createElement(line.strong ? "strong" : "p");
      if (!line.strong) {
        element.className = "muted";
      }
      element.textContent = line.text;
      card.append(element);
    }
    container.append(card);
  }
}

function renderAiPerceptionPreview() {
  if (!dom.aiPerceptionPreviewResult) {
    return;
  }

  if (!state.aiPerceptionPreview) {
    dom.aiPerceptionPreviewResult.textContent = "尚未生成预览。";
    return;
  }

  dom.aiPerceptionPreviewResult.textContent = JSON.stringify(state.aiPerceptionPreview, null, 2);
}

function renderAiPerceptionSettings() {
  if (!dom.aiPerceptionSection) {
    return;
  }

  renderAiPerceptionSummary();
  renderAiPerceptionProviderOptions();
  renderAiPerceptionProviderHint();
  renderAiPerceptionNoticeList();
  populateAiPerceptionSessionOptions();
  renderAiPerceptionPreview();

  if (state.aiPerceptionConfig && state.pendingAiPerception) {
    dom.aiPerceptionCloudEnabled.value = String(state.pendingAiPerception.cloud_enabled);
    dom.aiPerceptionTierSelect.value = state.pendingAiPerception.selected_tier;
    dom.aiPerceptionContextEnabled.value = String(state.pendingAiPerception.context_enabled);
    dom.aiPerceptionContextEnabled.disabled = state.pendingAiPerception.selected_tier !== "layer_3";

    const latestConsent = state.aiPerceptionConfig.latest_consent;
    if (dom.aiPerceptionConsentStatus) {
      if (!state.pendingAiPerception.cloud_enabled) {
        dom.aiPerceptionConsentStatus.textContent = "云端 AI 感知当前关闭，不需要 consent。";
      } else if (state.aiPerceptionConfig.consent_required) {
        dom.aiPerceptionConsentStatus.textContent = "当前设置已经保存，但还需要重新确认 consent 才能参与后续预览。";
      } else if (state.aiPerceptionConfig.active_consent) {
        dom.aiPerceptionConsentStatus.textContent = `当前 consent 生效于 ${state.aiPerceptionConfig.active_consent.consented_at}。`;
      } else if (latestConsent?.invalidated_reason) {
        dom.aiPerceptionConsentStatus.textContent = `最近一次 consent 已失效：${getAiPerceptionReasonLabel(latestConsent.invalidated_reason)}。`;
      } else {
        dom.aiPerceptionConsentStatus.textContent = "当前尚未有可生效的 consent。";
      }
    }
  }

  renderAiPerceptionHistory(
    dom.aiPerceptionConsentHistory,
    state.aiPerceptionConsents.slice(0, 4),
    "还没有 consent 历史。",
    (item) => [
      { strong: true, text: `${getAiPerceptionProviderLabel(item.provider_id)} · ${AI_PERCEPTION_TIER_META[item.tier]?.label || item.tier}` },
      { text: `授权时间：${item.consented_at}` },
      { text: item.invalidated_reason ? `状态：已失效（${getAiPerceptionReasonLabel(item.invalidated_reason)}）` : "状态：当前记录仍有效" },
    ],
  );
  renderAiPerceptionHistory(
    dom.aiPerceptionAuditHistory,
    state.aiPerceptionAudit.slice(0, 4),
    "还没有 AI 感知审计记录。",
    (item) => [
      { strong: true, text: `${getAiPerceptionActionLabel(item.action_type)}${item.session_id ? ` · ${item.session_id}` : ""}` },
      { text: `时间：${item.recorded_at}` },
      { text: item.block_reason ? `结果：${getAiPerceptionReasonLabel(item.block_reason)}` : `结果：${item.allowed ? "允许" : "未允许"}` },
    ],
  );

  setAiPerceptionLoading(false);
}

async function loadAiPerceptionSettings({ force = false } = {}) {
  if (!dom.aiPerceptionSection) {
    return;
  }
  if (!force && state.aiPerceptionConfig) {
    renderAiPerceptionSettings();
    return;
  }

  setAiPerceptionLoading(true);
  try {
    const [config, consents, audit] = await Promise.all([
      api.getAiPerceptionSettings(),
      api.getAiPerceptionConsents(),
      api.getAiPerceptionAudit(),
    ]);
    state.aiPerceptionConfig = config;
    state.pendingAiPerception = buildAiPerceptionPendingState(config);
    state.aiPerceptionConfirmations = buildAiPerceptionConfirmations(config.notice_requirements || []);
    state.aiPerceptionConsents = consents.items || [];
    state.aiPerceptionAudit = audit.items || [];
    state.aiPerceptionPreview = null;
    renderAiPerceptionSettings();
  } catch (error) {
    state.aiPerceptionConfig = null;
    state.pendingAiPerception = null;
    state.aiPerceptionConfirmations = {};
    state.aiPerceptionConsents = [];
    state.aiPerceptionAudit = [];
    state.aiPerceptionPreview = null;
    renderAiPerceptionSettings();
    showBanner(getErrorMessage(error), "error");
  } finally {
    setAiPerceptionLoading(false);
  }
}

async function saveAiPerceptionSettings() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持修改 AI 感知设置。", "info");
    return;
  }
  if (!state.pendingAiPerception) {
    return;
  }

  const token = await ensureLocalToken("ai_perception_settings", "AI 感知设置保存已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  setAiPerceptionLoading(true);
  try {
    const result = await api.updateAiPerceptionSettings(state.pendingAiPerception, token);
    await loadAiPerceptionSettings({ force: true });
    showBanner(
      result.consent_required
        ? "AI 感知设置已保存，当前边界需要重新确认 consent。"
        : "AI 感知设置已保存。",
      "info",
    );
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  } finally {
    setAiPerceptionLoading(false);
  }
}

async function submitAiPerceptionConsent() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持提交 AI 感知授权。", "info");
    return;
  }
  if (!state.pendingAiPerception || !state.aiPerceptionConfig) {
    return;
  }
  if (!hasAllAiPerceptionConfirmationsChecked()) {
    showBanner("请选择一个授权层级并确认技术承诺后再提交 consent。", "info");
    return;
  }

  const token = await ensureLocalToken("ai_perception_consent", "AI 感知授权确认已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  setAiPerceptionLoading(true);
  try {
    await api.submitAiPerceptionConsent({
      provider_id: state.pendingAiPerception.selected_provider_id,
      tier: state.pendingAiPerception.selected_tier,
      context_enabled: state.pendingAiPerception.context_enabled,
      confirmations: state.aiPerceptionConfirmations,
    }, token);
    await loadAiPerceptionSettings({ force: true });
    showBanner("AI 感知授权已确认。", "info");
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  } finally {
    setAiPerceptionLoading(false);
  }
}

async function previewAiPerception() {
  if (state.runtimeMode.isDemo) {
    showBanner("演示模式不支持生成 AI 感知预览。", "info");
    return;
  }

  const sessionId = dom.aiPerceptionSessionSelect?.value || "";
  if (!sessionId) {
    showBanner("请先选择一条会话再生成预览。", "info");
    return;
  }

  const token = await ensureLocalToken("ai_perception_preview", "AI 感知预览已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  setAiPerceptionLoading(true);
  try {
    state.aiPerceptionPreview = await api.previewAiPerception(sessionId, token);
    const audit = await api.getAiPerceptionAudit();
    state.aiPerceptionAudit = audit.items || [];
    renderAiPerceptionSettings();
    const feedback = getAiPerceptionPreviewFeedback(state.aiPerceptionPreview);
    showBanner(feedback.message, feedback.tone);
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  } finally {
    setAiPerceptionLoading(false);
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

function applyViewVisibility(view) {
  for (const scope of VIEW_SCOPES) {
    const elements = document.querySelectorAll(`[data-view-scope="${scope}"]`);
    for (const element of elements) {
      element.classList.toggle("hidden", scope !== view);
    }
  }
}

function applyNavState(view) {
  dom.navToday?.classList.toggle("is-active", view === "today");
  dom.navStats?.classList.toggle("is-active", view === "stats");
  dom.navSettings?.classList.toggle("is-active", view === "settings");
}

function switchView(view) {
  state.activeView = view;
  applyNavState(view);
  applyViewVisibility(view);

  if (view === "stats") {
    loadStatsView();
  }
  if (view === "settings") {
    loadReminderSettings();
    renderReminderDebugLab();
    loadAiPerceptionSettings();
    populateAiPerceptionSessionOptions();
  }
  if (view === "today") {
    loadReminders({ force: true });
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
    const [byDay, byApp, byCategory] = await Promise.all([
      api.getStats(range, { groupBy: "day" }),
      api.getStats(range, { groupBy: "app", topN: 10 }),
      api.getStats(range, { groupBy: "category" }),
    ]);

    renderStatsTable(dom.statsByDayTable, byDay.items || [], "day");
    renderStatsTable(dom.statsByAppTable, byApp.items || [], "app");
    renderStatsTable(dom.statsByCategoryTable, byCategory.items || [], "category");
  } catch (error) {
    showBanner(getErrorMessage(error), "error");
  }
}

function renderStatsTable(tableElement, items, type) {
  if (!tableElement) {
    return;
  }
  const tbody = tableElement.querySelector("tbody");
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

  const rows = type === "day"
    ? [...items].sort((a, b) => (a.group > b.group ? 1 : -1))
    : items;

  for (const item of rows) {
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

function setupReminderPolling() {
  if (state.runtimeMode.isDemo) {
    return;
  }

  setInterval(loadReminders, 60000);
  setTimeout(loadReminders, 2000);
}

async function loadReminders({ force = false } = {}) {
  if ((!force && state.activeView !== "today") || !dom.reminderArea) {
    return;
  }

  try {
    const result = await api.listInterventions({
      pending_only: true,
      limit: 5,
      types: ["drift_reminder"],
    });
    renderReminders(result.items || []);
  } catch (error) {
    console.error("加载提醒失败:", error);
  }
}

function renderReminders(reminders) {
  if (!dom.reminderArea) {
    return;
  }
  dom.reminderArea.innerHTML = "";

  for (const reminder of reminders) {
    const card = document.createElement("div");
    card.className = "reminder-card";
    card.style.animation = "slideDown 0.3s ease";

    const content = document.createElement("div");
    content.className = "reminder-content";
    content.innerHTML = `<span class="reminder-icon">🔔</span><p>${reminder.trigger_reason}</p>`;

    const actions = document.createElement("div");
    actions.className = "reminder-actions";

    const acceptButton = document.createElement("button");
    acceptButton.className = "button button-secondary";
    acceptButton.textContent = "知道了";
    acceptButton.onclick = () => respondReminder(reminder.intervention_id, "accepted");

    const dismissButton = document.createElement("button");
    dismissButton.className = "button button-secondary";
    dismissButton.textContent = "忽略";
    dismissButton.onclick = () => respondReminder(reminder.intervention_id, "dismissed");

    actions.append(acceptButton, dismissButton);
    card.append(content, actions);
    dom.reminderArea.append(card);
  }
}

async function respondReminder(interventionId, responseValue) {
  const token = await ensureLocalToken("intervention_response", "响应提醒已取消：未提供本地 Token。");
  if (!token) {
    return;
  }

  try {
    await api.respondToIntervention(interventionId, responseValue, token);
    await loadReminders({ force: true });
  } catch (error) {
    if (error instanceof ApiError && (error.code === "UNAUTHORIZED_CALLER" || error.code === "TOKEN_REQUIRED")) {
      api.clearToken();
      syncLocalTokenUi();
    }
    showBanner(getErrorMessage(error), "error");
  }
}
