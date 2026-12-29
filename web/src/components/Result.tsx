import { useState } from 'react';
import { findSample } from '../api/samples';
import type { Lang, OkResult, PredictResponse } from '../api/types';
import { AdviceCard } from './AdviceCard';
import { HelpCard, Meter, SamplePicture, ScreenTitle, texts, Tips } from './shared';

/** What the result was made from: a photo, one of the built-in samples, or a past check. */
export type Origin = { from: 'photo'; url: string } | { from: 'sample'; key: string } | { from: 'history' };

interface Props {
  lang: Lang;
  result: PredictResponse;
  origin: Origin;
  onAgain: () => void;
  onHistory: () => void;
}

export function Result({ lang, result, origin, onAgain, onHistory }: Props) {
  const { t } = texts(lang);
  const needsRetake = result.status !== 'ok';

  return (
    <div className="columns">
      <Picture lang={lang} result={result} origin={origin} />
      <div className="main-col stack">
        {result.sample && (
          <p className="sample-tag">{origin.from === 'photo' ? t.sampleResultOwnPhoto : t.sampleResult}</p>
        )}

        {result.status === 'uncertain' && (
          <section className="card warn">
            <ScreenTitle>{t.unsureTitle}</ScreenTitle>
            <p>{t.unsureBody}</p>
            <Tips lang={lang} />
            <Meter label={t.confidence} value={result.confidence} tone="amber" />
          </section>
        )}
        {result.status === 'not_a_leaf' && (
          <section className="card warn">
            <ScreenTitle>{t.notLeafTitle}</ScreenTitle>
            <p>{t.notLeafBody}</p>
            <Tips lang={lang} />
          </section>
        )}
        {result.status === 'ok' &&
          (result.disease.is_healthy ? (
            <section className="card good">
              <span className="kicker">{result.crop.name[lang]}</span>
              <ScreenTitle>{t.healthyTitle}</ScreenTitle>
              <p>{t.healthyBody}</p>
              <Meter label={t.confidence} value={result.confidence} />
            </section>
          ) : (
            <Diagnosis lang={lang} result={result} />
          ))}

        <div className="chips">
          <button className="btn primary" onClick={onAgain}>
            {needsRetake ? t.retake : t.another}
          </button>
          {origin.from === 'history' && (
            <button className="btn plain" onClick={onHistory}>
              {t.backToHistory}
            </button>
          )}
        </div>
        {(needsRetake || (result.status === 'ok' && !result.disease.is_healthy)) && <HelpCard lang={lang} />}
      </div>
    </div>
  );
}

function Diagnosis({ lang, result }: { lang: Lang; result: OkResult }) {
  const { t, cause, level } = texts(lang);
  const { disease, severity, advice } = result;
  const intro = [
    disease.name[lang],
    severity && `${t.severity}: ${level[severity.level]}`,
  ]
    .filter(Boolean)
    .join('. ');

  return (
    <>
      <section className="card">
        <div className="stack-xs">
          <span className="kicker">{result.crop.name[lang]}</span>
          <ScreenTitle>{disease.name[lang]}</ScreenTitle>
          <span className="tag">{cause[disease.cause_type]}</span>
        </div>

        <Meter label={t.confidence} value={result.confidence} />

        {severity ? (
          <div className="stack-s">
            <div className="row-between strong wrap">
              <span>{t.severity}</span>
              <span>
                {Math.round(severity.lesion_area_pct)}% {t.ofLeaf}
              </span>
            </div>
            <ul className="levels">
              {(['early', 'moderate', 'severe'] as const).map((k) => (
                <li key={k} className={k === severity.level ? k : ''} aria-current={k === severity.level || undefined}>
                  {level[k]}
                </li>
              ))}
            </ul>
            {!severity.scale_confirmed && <p className="note">{t.sevNote}</p>}
          </div>
        ) : (
          <p className="note">{t.severityMissing}</p>
        )}

        <div className="stack-xs">
          <span className="strong">{t.others}</span>
          <ul className="others">
            {result.top3.map((o) => (
              <li key={o.id}>
                <span>{o.name[lang]}</span>
                <span className="bar" aria-hidden="true">
                  <span style={{ width: `${o.confidence * 100}%` }} />
                </span>
                <span>{Math.round(o.confidence * 100)}%</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {advice ? (
        <AdviceCard advice={advice} lang={lang} intro={intro} />
      ) : (
        <section className="card">
          <h2 className="big">{t.advice}</h2>
          <p>{t.adviceMissing}</p>
        </section>
      )}
    </>
  );
}

function Picture({ lang, result, origin }: Pick<Props, 'lang' | 'result' | 'origin'>) {
  const { t } = texts(lang);
  const [showHeat, setShowHeat] = useState(false);
  const heat = result.gradcam_image;

  if (origin.from === 'history') return <p className="card photo-col note">{t.photoNotKept}</p>;

  const sample = origin.from === 'sample' ? findSample(origin.key) : null;
  return (
    <section className="card photo-col">
      <div className={`frame ${sample && result.status === 'uncertain' ? 'blurred' : ''}`}>
        {sample ? (
          <SamplePicture kind={sample.picture} spots={sample.spots} label={t.sampleImg} />
        ) : (
          <img className="picture" src={(origin as { url: string }).url} alt={t.yourPhoto} />
        )}
        {/* The heat layer covers the whole photo, so it is stretched to the same box. */}
        {showHeat && heat && <img className="heat" src={`data:image/png;base64,${heat}`} alt={t.heatmap} />}
        {sample && <span className="caption">{t.sampleImg}</span>}
      </div>
      {heat && (
        <>
          <div role="group" aria-label={t.imageView} className="switch">
            <button className="btn" aria-pressed={!showHeat} onClick={() => setShowHeat(false)}>
              {t.photo}
            </button>
            <button className="btn" aria-pressed={showHeat} onClick={() => setShowHeat(true)}>
              {t.heatmap}
            </button>
          </div>
          <p className="note">{result.sample ? t.heatNoteSample : t.heatNote}</p>
        </>
      )}
    </section>
  );
}
