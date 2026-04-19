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
    aliases: ["wechat", "wechatappex"],
    hue: 145,
  },
  code: {
    label: "VS Code",
    badge: "VS",
    aliases: ["vscode"],
    hue: 214,
  },
  powershell: {
    label: "PowerShell",
    badge: "PS",
    aliases: ["pwsh"],
    hue: 221,
  },
  windowsterminal: {
    label: "Windows Terminal",
    badge: "WT",
    aliases: ["microsoftterminal", "terminal"],
    hue: 200,
  },
  chrome: {
    label: "Chrome",
    badge: "CH",
    aliases: ["googlechrome"],
    hue: 38,
  },
  msedge: {
    label: "Microsoft Edge",
    badge: "ME",
    aliases: ["microsoftedge", "edge"],
    hue: 201,
  },
  firefox: {
    label: "Firefox",
    badge: "FF",
    aliases: [],
    hue: 18,
  },
  qq: {
    label: "QQ",
    badge: "QQ",
    aliases: [],
    hue: 225,
  },
  wps: {
    label: "WPS",
    badge: "WP",
    aliases: ["wpsoffice"],
    hue: 6,
  },
  doubao: {
    label: "豆包",
    badge: "豆",
    aliases: [],
    hue: 28,
  },
  antigravity: {
    label: "Antigravity",
    badge: "AN",
    aliases: [],
    hue: 258,
  },
};

const APP_ALIAS_TO_KEY = Object.entries(APP_DISPLAY_META).reduce((lookup, [canonicalKey, meta]) => {
  lookup[canonicalKey] = canonicalKey;
  for (const alias of meta.aliases || []) {
    lookup[alias] = canonicalKey;
  }
  return lookup;
}, {});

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
    .replace(/[\s_-]+/g, "")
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

function hashString(value) {
  let hash = 2166136261;

  for (const char of String(value || "")) {
    hash ^= char.charCodeAt(0);
    hash = Math.imul(hash, 16777619);
  }

  return hash >>> 0;
}

function getStableHue(key) {
  return hashString(key) % 360;
}

function buildAppColorTokens(hue) {
  const normalizedHue = ((Number(hue) % 360) + 360) % 360;

  return {
    chipBg: `hsl(${normalizedHue}, 68%, 95%)`,
    chipBorder: `hsl(${normalizedHue}, 46%, 79%)`,
    badgeBg: `hsl(${normalizedHue}, 62%, 84%)`,
    textColor: `hsl(${normalizedHue}, 34%, 28%)`,
    badgeTextColor: `hsl(${normalizedHue}, 40%, 24%)`,
  };
}

export function getAppDisplayMeta(rawName) {
  const key = normalizeAppKey(rawName);
  const canonicalKey = APP_ALIAS_TO_KEY[key] || key;
  const preset = APP_DISPLAY_META[canonicalKey];

  if (preset) {
    return {
      rawName,
      key,
      canonicalKey,
      label: preset.label,
      badge: preset.badge,
      ...buildAppColorTokens(preset.hue),
    };
  }

  const label = humanizeAppName(rawName);
  return {
    rawName,
    key,
    canonicalKey,
    label,
    badge: toBadge(label),
    ...buildAppColorTokens(getStableHue(canonicalKey)),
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

export function getCompactDisplayLabel(labelName) {
  const normalized = normalizeDisplayLabel(labelName, "unknown").trim();
  if (!normalized) {
    return CATEGORY_META.unknown.shortLabel;
  }

  if (/[\u3400-\u9fff]/.test(normalized)) {
    return normalized.slice(0, 2);
  }

  const collapsed = normalized.replace(/[^A-Za-z0-9]/g, "");
  if (collapsed) {
    return collapsed.slice(0, 3).toUpperCase();
  }

  return normalized.slice(0, 2).toUpperCase();
}

export function getDisplayLabel(entity) {
  if (!entity) {
    return CATEGORY_META.unknown.label;
  }
  return normalizeDisplayLabel(entity.label || entity.label_name, entity.category || entity.category_id);
}
