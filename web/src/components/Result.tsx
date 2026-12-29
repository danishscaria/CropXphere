import { useState, type MouseEvent } from 'react';
import type { Lang, OkResult, Point, PredictResponse } from '../api/types';
import { AdviceCard } from './AdviceCard';
import { HelpCard, Meter, ScreenTitle, texts, Tips } from './shared';

/** What the result was made from: a photo, a sample picture, or a past check. */
export type Origin = { from: 'photo' | 'sample'; url: string } | { from: 'history' };

interface Props {
  lang: Lang;
  result: PredictResponse;
  origin: Origin;
  /** Checks the same photo again, with a point on the leaf. Missing when there is no photo to check. */
  onTapLeaf?: (tap: Point) => void;
  onAgain: () => void;
  onHistory: () => void;
}

export function Result({ lang, result, origin, onTapLeaf, onAgain, onHistory }: Props) {
  const { t } = texts(lang);
  const needsRetake = result.status !== 'ok';

  return (
    <div className="columns">
      <Picture lang={lang} result={result} origin={origin} onTapLeaf={onTapLeaf} />
      <div className="main-col stack">
        {result.sample && (
          <p className="sample-tag">{origin.from === 'photo' && result.status === 'ok' ? t.sampleResultOwnPhoto : t.sampleResult}</p>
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

type View = 'photo' | 'leaf' | 'heat';

function Picture({ lang, result, origin, onTapLeaf }: Pick<Props, 'lang' | 'result' | 'origin' | 'onTapLeaf'>) {
  const { t } = texts(lang);
  const layers = { photo: null, leaf: result.leaf_image, heat: result.gradcam_image };
  // Start with the leaf that was found, so that a wrong one is noticed.
  const [view, setView] = useState<View>(layers.leaf ? 'leaf' : 'photo');
  const [tapping, setTapping] = useState(false);

  if (origin.from === 'history') return <p className="card photo-col note">{t.photoNotKept}</p>;

  const isSample = origin.from === 'sample';
  const names = { photo: t.photo, leaf: t.leafView, heat: t.heatmap };
  const views = (['photo', 'leaf', 'heat'] as const).filter((v) => v === 'photo' || layers[v]);
  const layer = tapping ? null : layers[view];

  function tap(e: MouseEvent<HTMLButtonElement>) {
    const box = e.currentTarget.getBoundingClientRect();
    const share = (at: number, start: number, size: number) => Math.min(0.999, Math.max(0, (at - start) / size));
    // Enter or Space on a keyboard has no position, so it means the middle.
    const at = e.detail === 0 ? { x: 0.5, y: 0.5 } : { x: share(e.clientX, box.left, box.width), y: share(e.clientY, box.top, box.height) };
    onTapLeaf?.(at);
  }

  return (
    <section className="card photo-col">
      <div className="frame">
        <img className="picture" src={origin.url} alt={isSample ? t.sampleImg : t.yourPhoto} />
        {/* The layers cover the whole photo, so they are stretched to the same box. */}
        {layer && <img className="layer" src={`data:image/png;base64,${layer}`} alt={names[view]} />}
        {tapping && <button className="layer tap" aria-label={t.tapLeaf} onClick={tap} />}
        {isSample && <span className="caption">{t.sampleImg}</span>}
      </div>
      {tapping ? (
        <>
          <p role="status">{t.tapLeaf}</p>
          <button className="btn plain" onClick={() => setTapping(false)}>
            {t.cancel}
          </button>
        </>
      ) : (
        views.length > 1 && (
          <>
            <div role="group" aria-label={t.imageView} className="switch">
              {views.map((v) => (
                <button key={v} className="btn" aria-pressed={view === v} onClick={() => setView(v)}>
                  {names[v]}
                </button>
              ))}
            </div>
            {view === 'leaf' && <p className="note">{t.leafNote}</p>}
            {view === 'heat' && <p className="note">{result.sample ? t.heatNoteSample : t.heatNote}</p>}
            {view === 'leaf' && onTapLeaf && (
              <button className="btn plain" onClick={() => setTapping(true)}>
                {t.leafWrong}
              </button>
            )}
          </>
        )
      )}
    </section>
  );
}
