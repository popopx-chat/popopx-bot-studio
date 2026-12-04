export type AdminStrings = Record<string, string>;

type Catalog = {
  fallback: string;
  locales: string[];
  rtl: string[];
  labels: Record<string, string>;
  admin: Record<string, AdminStrings>;
};

const EMPTY: Catalog = {
  fallback: "en",
  locales: ["en"],
  rtl: ["ar"],
  labels: { en: "English" },
  admin: { en: {} },
};

let cached: Catalog | null = null;

export function getCatalog(): Catalog {
  if (cached) return cached;
  const node = document.getElementById("i18n-catalog");
  let parsed: Catalog | null = null;
  try {
    parsed = node ? (JSON.parse(node.textContent || "{}") as Catalog) : null;
  } catch {
    parsed = null;
  }
  cached = parsed && parsed.admin && parsed.locales ? parsed : EMPTY;
  return cached;
}

const ALIAS: Record<string, string> = {
  zh: "zh-Hans",
  "zh-cn": "zh-Hans",
  "zh-sg": "zh-Hans",
  "zh-hans": "zh-Hans",
  "zh-hans-cn": "zh-Hans",
  "zh-tw": "zh-Hant",
  "zh-hk": "zh-Hant",
  "zh-mo": "zh-Hant",
  "zh-hant": "zh-Hant",
  "zh-hant-tw": "zh-Hant",
  "zh-hant-hk": "zh-Hant",
  pt: "pt-BR",
};

export function normalizeLocale(tag: string): string {
  const catalog = getCatalog();
  const map: Record<string, string> = {};
  for (const code of catalog.locales) map[code.toLowerCase()] = code;
  const text = String(tag || "").trim().replace(/_/g, "-").toLowerCase();
  if (!text) return "";
  if (map[text]) return map[text];
  if (ALIAS[text]) return ALIAS[text];
  const base = text.split("-")[0];
  return ALIAS[base] || map[base] || "";
}

export function currentLocale(): string {
  const saved = normalizeLocale(localStorage.getItem("popopx.locale") || "");
  if (saved) return saved;
  const languages = navigator.languages && navigator.languages.length
    ? navigator.languages
    : [navigator.language || "en"];
  for (const candidate of languages) {
    const normalized = normalizeLocale(candidate);
    if (normalized) return normalized;
  }
  return getCatalog().fallback || "en";
}

export type Translate = (key: string, fallback?: string) => string;

export function makeT(locale: string): Translate {
  const catalog = getCatalog();
  const table = catalog.admin[locale] || {};
  const base = catalog.admin[catalog.fallback] || {};
  return (key: string, fallback?: string) => table[key] || base[key] || fallback || key;
}

export function isRtl(locale: string): boolean {
  return getCatalog().rtl.includes(locale);
}
