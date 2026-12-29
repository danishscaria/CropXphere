import { useEffect, useRef, type ReactNode } from 'react';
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

/** The leaf (or, for "not a leaf", the cup) drawn when a sample has no photo. */
export function SamplePicture({ kind, spots, label }: { kind: 'leaf' | 'cup'; spots: number[][]; label: string }) {
  return (
    <svg viewBox="0 0 100 100" role="img" aria-label={label} className="picture">
      <rect width="100" height="100" fill="#D3DECE" />
      {kind === 'leaf' ? (
        <g transform="translate(11 11) scale(0.78)" strokeLinecap="round" fill="none">
          <path d="M50 4C88 14 96 58 50 96 4 58 12 14 50 4Z" fill="#5FA95F" stroke="#3E7F45" strokeWidth="1.2" />
          <path d="M50 96V12M50 78 30 62M50 66 72 48M50 52 30 38M50 40 68 28" stroke="#3E7F45" strokeWidth="1.1" />
        </g>
      ) : (
        <g fill="none">
          <path d="M66 42h8a10 10 0 0 1 0 22h-9" stroke="#8C5A3C" strokeWidth="5" />
          <path d="M26 34h42v32a12 12 0 0 1-12 12H38a12 12 0 0 1-12-12Z" fill="#B9774F" />
          <ellipse cx="47" cy="34" rx="21" ry="5" fill="#5A3416" />
        </g>
      )}
      {spots.map(([x, y, size], i) => (
        <circle key={i} cx={x} cy={y} r={size / 2} fill="#7B4A22" stroke="#5A3416" strokeWidth="0.6" />
      ))}
    </svg>
  );
}
