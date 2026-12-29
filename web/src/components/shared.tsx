import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Lang } from '../api/types';
import { HELPLINE } from '../config';
import { causeNames, errorTexts, levelNames, strings } from '../i18n';

/** Everything a component needs in the chosen language. */
export const texts = (lang: Lang) => ({
  t: strings[lang],
  cause: causeNames[lang],
  level: levelNames[lang],
  error: errorTexts[lang],
});

/** The title of a new screen. It takes the focus, so screen readers announce the change. */
export function ScreenTitle({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    window.scrollTo?.(0, 0);
    ref.current?.focus({ preventScroll: true });
  }, []);
  return (
    <h1 ref={ref} tabIndex={-1}>
      {children}
    </h1>
  );
}

export function Meter({ label, value, tone = '' }: { label: string; value: number; tone?: string }) {
  const pct = `${Math.round(value * 100)}%`;
  return (
    <div className={`meter ${tone}`}>
      <div className="row-between">
        <span>{label}</span>
        <span>{pct}</span>
      </div>
      <div className="bar" aria-hidden="true">
        <div style={{ width: pct }} />
      </div>
    </div>
  );
}

export function Tips({ lang }: { lang: Lang }) {
  return (
    <ul className="tips">
      {strings[lang].tips.map((tip) => (
        <li key={tip}>{tip}</li>
      ))}
    </ul>
  );
}

export function HelpCard({ lang }: { lang: Lang }) {
  const t = strings[lang];
  return (
    <section className="card">
      <h2>{t.helpTitle}</h2>
      <p>{t.helpBody}</p>
      <a className="btn outline" href={`tel:${HELPLINE.tel}`}>
        {t.call} {HELPLINE.display}
      </a>
    </section>
  );
}

/** Explains a long wait after a few seconds, for example while a free host wakes up. */
export function SlowNote({ text = '', slowText }: { text?: string; slowText: string }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 6000);
    return () => clearTimeout(timer);
  }, []);
  return (
    <p className="note" role="status">
      {slow ? slowText : text}
    </p>
  );
}
