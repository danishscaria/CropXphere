import { useEffect, useState } from 'react';
import type { Lang } from '../api/types';
import { strings } from '../i18n';
import { ScreenTitle, SlowNote } from './shared';

/**
 * The server sends one answer at the end, so these steps follow a timer, not the server.
 * The last step stays open until the answer arrives.
 */
export function Checking({ lang, onCancel }: { lang: Lang; onCancel: () => void }) {
  const t = strings[lang];
  const [step, setStep] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setStep((s) => Math.min(s + 1, t.steps.length - 1)), 650);
    return () => clearInterval(timer);
  }, [t.steps.length]);

  return (
    <section className="card narrow">
      <div className="with-spinner">
        <span className="spinner" aria-hidden="true" />
        <ScreenTitle>{t.analyzing}</ScreenTitle>
      </div>
      <ol className="steps">
        {t.steps.map((label, i) => (
          <li key={label} className={i < step ? 'done' : i === step ? 'now' : ''}>
            <span className="dot" aria-hidden="true">
              {i < step && '✓'}
            </span>
            {label}
          </li>
        ))}
      </ol>
      <SlowNote slowText={t.waking} />
      <button className="btn plain" onClick={onCancel}>
        {t.cancel}
      </button>
    </section>
  );
}
