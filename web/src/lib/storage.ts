import type { Lang, PredictResponse } from '../api/types';

const LANG_KEY = 'cropxphere.lang';
const HISTORY_KEY = 'cropxphere.history.v1';
const MAX_ENTRIES = 50;

export interface HistoryEntry {
  id: string;
  at: string;
  result: PredictResponse;
}

// Storage can be full or switched off. The app must still work, so failures are ignored.
function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* ignore */
  }
}

export function loadLang(): Lang {
  const saved = read(LANG_KEY);
  if (saved === 'en' || saved === 'ml') return saved;
  return navigator.language?.toLowerCase().startsWith('ml') ? 'ml' : 'en';
}
export const saveLang = (lang: Lang) => write(LANG_KEY, lang);

export function loadHistory(): HistoryEntry[] {
  try {
    const list = JSON.parse(read(HISTORY_KEY) ?? '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

/** Keeps the answer but not the photo or the pictures made from it. `replace` drops the newest entry first. */
export function addToHistory(list: HistoryEntry[], result: PredictResponse, replace = false): HistoryEntry[] {
  const entry: HistoryEntry = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    at: new Date().toISOString(),
    result: { ...result, leaf_image: null, gradcam_image: null } as PredictResponse,
  };
  const next = [entry, ...list.slice(replace ? 1 : 0)].slice(0, MAX_ENTRIES);
  write(HISTORY_KEY, JSON.stringify(next));
  return next;
}

export function clearHistory(): HistoryEntry[] {
  write(HISTORY_KEY, '[]');
  return [];
}
