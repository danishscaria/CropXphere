import { useState } from 'react';
import type { Lang, PredictResponse } from '../api/types';
import type { HistoryEntry } from '../lib/storage';
import { ScreenTitle, texts } from './shared';

interface Props {
  lang: Lang;
  entries: HistoryEntry[];
  onOpen: (entry: HistoryEntry) => void;
  onClear: () => void;
}

export function History({ lang, entries, onOpen, onClear }: Props) {
  const { t } = texts(lang);
  const [asking, setAsking] = useState(false);
  const date = new Intl.DateTimeFormat(lang === 'ml' ? 'ml-IN' : 'en-IN', { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <section className="narrow stack">
      <ScreenTitle>{t.histTitle}</ScreenTitle>
      {entries.length === 0 ? (
        <p>{t.histEmpty}</p>
      ) : (
        <>
          <p className="note">{t.histNote}</p>
          <ul className="history">
            {entries.map((entry) => {
              const row = describe(entry.result, lang);
              return (
                <li key={entry.id}>
                  <button onClick={() => onOpen(entry)}>
                    <span className="grow">
                      <span className="strong">{row.title}</span>
                      <span className="note">
                        {date.format(new Date(entry.at))}
                        {entry.result.confidence !== null &&
                          ` · ${Math.round(entry.result.confidence * 100)}% ${t.confidenceWord}`}
                        {entry.result.sample && ` · ${t.sample}`}
                      </span>
                    </span>
                    {row.badge && <span className={`badge ${row.tone}`}>{row.badge}</span>}
                  </button>
                </li>
              );
            })}
          </ul>
          {asking ? (
            <div className="chips" role="group" aria-label={t.clearSure}>
              <span className="strong">{t.clearSure}</span>
              <button
                className="btn danger"
                onClick={() => {
                  setAsking(false);
                  onClear();
                }}
              >
                {t.clearYes}
              </button>
              <button className="btn plain" onClick={() => setAsking(false)}>
                {t.cancel}
              </button>
            </div>
          ) : (
            <button className="btn plain start" onClick={() => setAsking(true)}>
              {t.clear}
            </button>
          )}
        </>
      )}
    </section>
  );
}

function describe(result: PredictResponse, lang: Lang): { title: string; badge: string; tone: string } {
  const { t, level } = texts(lang);
  const crop = result.crop.name[lang];
  if (result.status === 'uncertain') return { title: crop, badge: t.badgeUnsure, tone: 'moderate' };
  if (result.status === 'not_a_leaf') return { title: crop, badge: t.badgeNotLeaf, tone: 'moderate' };
  if (result.disease.is_healthy) return { title: crop, badge: t.badgeHealthy, tone: 'early' };
  return {
    title: `${crop} · ${result.disease.name[lang]}`,
    badge: result.severity ? level[result.severity.level] : '',
    tone: result.severity?.level ?? '',
  };
}
