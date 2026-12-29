import { useState } from 'react';
import type { Advice, Lang } from '../api/types';
import { strings } from '../i18n';
import { isReviewed } from '../lib/advice';
import { useSpeech } from '../lib/useSpeech';

type Tab = 'organic' | 'chemical' | 'safety';
interface Row {
  title: string;
  dose?: string | null;
  interval?: string | null;
  notes?: string;
}

function rowsFor(advice: Advice, tab: Tab, lang: Lang): Row[] {
  const reviewed = isReviewed(advice);
  if (tab === 'safety') return advice.safety.map((s) => ({ title: s[lang] }));
  if (tab === 'organic') {
    return advice.organic.map((o) => ({
      title: o.text[lang],
      ...(reviewed && { dose: o.dose, interval: o.interval }),
    }));
  }
  if (!reviewed) return [];
  return advice.chemical.map((c) => ({
    title: c.ingredient,
    dose: c.dose,
    interval: c.interval,
    notes: c.notes?.[lang],
  }));
}

/** `intro` is read aloud before the advice: the disease name and severity. */
export function AdviceCard({ advice, lang, intro }: { advice: Advice; lang: Lang; intro: string }) {
  const t = strings[lang];
  const [tab, setTab] = useState<Tab>('organic');
  const speech = useSpeech(lang);
  const reviewed = isReviewed(advice);
  const rows = rowsFor(advice, tab, lang);
  // Before review, the organic and chemical tabs always say that something is still missing.
  const message = !reviewed && tab !== 'safety' ? (rows.length ? t.pendingMore : t.pending) : rows.length === 0 ? t.noneListed : null;

  const spoken = [
    intro,
    ...rows.flatMap((r) => [
      r.title,
      r.dose && `${t.dose}: ${r.dose}`,
      r.interval && `${t.interval}: ${r.interval}`,
      r.notes,
    ]),
    message,
  ]
    .filter(Boolean)
    .map((part) => String(part).replace(/\.$/, ''))
    .join('. ');

  const { source, review } = advice;

  return (
    <section className="card">
      <div className="row-between wrap">
        <h2 className="big">{t.advice}</h2>
        {!speech.missing && (
          <button
            className="btn chip listen"
            aria-pressed={speech.playing}
            onClick={() => (speech.playing ? speech.stop() : speech.play(spoken))}
          >
            {speech.playing ? t.stop : t.listen}
          </button>
        )}
      </div>
      {speech.missing && <p className="note">{t.noVoice}</p>}

      <div role="group" aria-label={t.adviceType} className="chips">
        {(['organic', 'chemical', 'safety'] as const).map((k) => (
          <button
            key={k}
            className="btn plain"
            aria-pressed={tab === k}
            onClick={() => {
              speech.stop();
              setTab(k);
            }}
          >
            {t[k]}
          </button>
        ))}
      </div>

      <ul className="advice">
        {rows.map((r) => (
          <li key={r.title}>
            <span>{r.title}</span>
            {r.dose && (
              <span>
                <b>{t.dose}:</b> {r.dose}
              </span>
            )}
            {r.interval && (
              <span>
                <b>{t.interval}:</b> {r.interval}
              </span>
            )}
            {r.notes && <span>{r.notes}</span>}
          </li>
        ))}
        {message && <li className="pending">{message}</li>}
      </ul>

      <dl>
        <dt>{t.source}</dt>
        <dd>
          {source.name} ({source.edition ?? t.editionPending})
          {source.page_or_url && `, ${source.page_or_url}`}
        </dd>
        <dt>{t.reviewed}</dt>
        <dd>{reviewed ? [review.reviewed_by, review.review_date].filter(Boolean).join(', ') : t.reviewPending}</dd>
      </dl>
    </section>
  );
}
