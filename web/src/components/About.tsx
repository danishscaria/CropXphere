import type { Lang } from '../api/types';
import { NO_SERVER } from '../config';
import { strings } from '../i18n';
import { HelpCard, ScreenTitle } from './shared';

export function About({ lang }: { lang: Lang }) {
  const t = strings[lang];
  return (
    <div className="narrow stack">
      <section className="card">
        <ScreenTitle>{t.aboutTitle}</ScreenTitle>
        <p>{t.aboutIntro}</p>
        <h2>{t.aboutLimitsTitle}</h2>
        <ul className="tips">
          {t.aboutLimits.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        <h2>{t.aboutAdviceTitle}</h2>
        <p>{t.aboutAdvice}</p>
        <h2>{t.aboutPrivacyTitle}</h2>
        <p>{NO_SERVER ? t.aboutPrivacySample : t.aboutPrivacy}</p>
      </section>
      <HelpCard lang={lang} />
    </div>
  );
}
