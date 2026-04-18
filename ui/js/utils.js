export const TOKEN_STORAGE_KEY = "screen-tracker.local-token";

export const CATEGORY_META = {
  code_development: {
    id: "code_development",
    label: "代码开发",
    shortLabel: "代码",
    accent: "var(--color-code)",
    soft: "var(--color-code-bg)",
  },
  instant_messaging: {
    id: "instant_messaging",
    label: "即时通讯",
    shortLabel: "通讯",
    accent: "var(--color-im)",
    soft: "var(--color-im-bg)",
  },
  browser: {
    id: "browser",
    label: "浏览器",
    shortLabel: "浏览器",
    accent: "var(--color-browser)",
    soft: "var(--color-browser-bg)",
  },
  gaming: {
    id: "gaming",
    label: "游戏",
    shortLabel: "游戏",
    accent: "var(--color-gaming)",
    soft: "var(--color-gaming-bg)",
  },
  learning: {
    id: "learning",
    label: "学习",
    shortLabel: "学习",
    accent: "var(--color-learning)",
    soft: "var(--color-learning-bg)",
  },
  unknown: {
    id: "unknown",
    label: "未分类",
    shortLabel: "未分类",
    accent: "var(--color-unknown)",
    soft: "var(--color-unknown-bg)",
  },
};

export const CATEGORY_OPTIONS = [
  CATEGORY_META.code_development,
  CATEGORY_META.instant_messaging,
  CATEGORY_META.browser,
  CATEGORY_META.gaming,
  CATEGORY_META.learning,
  CATEGORY_META.unknown,
];

export const APP_DISPLAY_META = {
  weixin: {
    label: "微信",
    badge: "微",
  },
  code: {
    label: "VS Code",
    badge: "VS",
  },
  powershell: {
    label: "PowerShell",
    badge: "PS",
  },
  windowsterminal: {
    label: "Windows Terminal",
    badge: "WT",
  },
  chrome: {
    label: "Chrome",
    badge: "CH",
  },
  msedge: {
    label: "Microsoft Edge",
    badge: "ME",
  },
  firefox: {
    label: "Firefox",
    badge: "FF",
  },
};

const WEEKDAYS = ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"];

function pad(value) {
  return String(value).padStart(2, "0");
}

export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

export function parseDateKey(dateKey) {
  const [year, month, day] = dateKey.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function toDateKey(dateLike) {
  const date = dateLike instanceof Date ? new Date(dateLike.getTime()) : new Date(dateLike);
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function getDayRange(dateLike) {
  const dateKey = typeof dateLike === "string" ? dateLike : toDateKey(dateLike);
  const startDate = parseDateKey(dateKey);
  const endDate = new Date(startDate.getTime());
  endDate.setHours(23, 59, 59, 0);
  const exclusiveEndDate = new Date(startDate.getTime());
  exclusiveEndDate.setDate(exclusiveEndDate.getDate() + 1);

  return {
    dateKey,
    start: `${dateKey}T00:00:00`,
    end: `${dateKey}T23:59:59`,
    startDate,
    endDate,
    exclusiveEndDate,
  };
}

export function shiftDate(dateKey, deltaDays) {
  const date = parseDateKey(dateKey);
  date.setDate(date.getDate() + deltaDays);
  return toDateKey(date);
}

export function isToday(dateKey) {
  return dateKey === toDateKey(new Date());
}

export function formatDuration(totalSeconds) {
  const safeSeconds = Math.max(0, Math.floor(Number(totalSeconds) || 0));
  const hours = Math.floor(safeSeconds / 3600);
  const minutes = Math.floor((safeSeconds % 3600) / 60);

  if (hours === 0) {
    return `${minutes}分`;
  }
  if (minutes === 0) {
    return `${hours}小时`;
  }
  return `${hours}小时${minutes}分`;
}

export function formatTime(isoString) {
  if (!isoString) {
    return "未知";
  }
  const date = new Date(isoString);
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function formatTimeRange(startIso, endIso) {
  return `${formatTime(startIso)} - ${formatTime(endIso)}`;
}

export function formatDayHeading(dateKey) {
  const date = parseDateKey(dateKey);
  return `${date.getMonth() + 1}月${date.getDate()}日`;
}

export function formatDaySubtitle(dateKey) {
  const date = parseDateKey(dateKey);
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日 ${WEEKDAYS[date.getDay()]}`;
}

export function sumDurations(items = []) {
  return items.reduce((total, item) => total + (Number(item.duration_sec) || 0), 0);
}

export function getCategoryMeta(categoryId) {
  return CATEGORY_META[categoryId] || CATEGORY_META.unknown;
}

function normalizeAppKey(rawName) {
  return String(rawName || "")
    .trim()
    .replace(/^.*[\\/]/, "")
    .replace(/\.exe$/i, "")
    .replace(/\s+/g, "")
    .toLowerCase();
}

function splitWords(value) {
  return value
    .replace(/^.*[\\/]/, "")
    .replace(/\.exe$/i, "")
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_-]+/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .split(" ")
    .filter(Boolean);
}

function toTitleCase(words = []) {
  return words
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ");
}

function toBadge(label) {
  const trimmed = String(label || "").trim();
  if (!trimmed) {
    return "?";
  }

  // Chinese labels look better with a single prominent character.
  if (/[\u3400-\u9fff]/.test(trimmed)) {
    return trimmed.charAt(0);
  }

  const words = trimmed.split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    return `${words[0].charAt(0)}${words[1].charAt(0)}`.toUpperCase();
  }

  const alnum = trimmed.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  return (alnum.slice(0, 2) || trimmed.charAt(0).toUpperCase());
}

function humanizeAppName(rawName) {
  const words = splitWords(rawName);
  if (!words.length) {
    return "未知应用";
  }
  return toTitleCase(words);
}

export function getAppDisplayMeta(rawName) {
  const key = normalizeAppKey(rawName);
  const preset = APP_DISPLAY_META[key];

  if (preset) {
    return {
      rawName,
      key,
      label: preset.label,
      badge: preset.badge,
    };
  }

  const label = humanizeAppName(rawName);
  return {
    rawName,
    key,
    label,
    badge: toBadge(label),
  };
}

export function normalizeDisplayLabel(labelName, categoryId) {
  const normalized = String(labelName || "").trim();
  if (!normalized) {
    return getCategoryMeta(categoryId).label;
  }

  if (CATEGORY_META[normalized]) {
    return CATEGORY_META[normalized].label;
  }

  return normalized;
}

export function getDisplayLabel(entity) {
  if (!entity) {
    return CATEGORY_META.unknown.label;
  }
  return normalizeDisplayLabel(entity.label || entity.label_name, entity.category || entity.category_id);
}
