import { useState } from 'react';
import { samples, type Sample } from '../api/samples';
import type { ClassesResponse, Lang } from '../api/types';
import { strings } from '../i18n';
import { ScreenTitle, SlowNote, Tips } from './shared';

interface Props {
  lang: Lang;
  classes: ClassesResponse | null;
  cropId: string | null;
  onCrop: (id: string) => void;
  onPhoto: (file: File) => void;
  onSample: (sample: Sample) => void;
}

export function Start({ lang, classes, cropId, onCrop, onPhoto, onSample }: Props) {
  const t = strings[lang];
  const [askForCrop, setAskForCrop] = useState(false);

  const picker = (id: string, className: string, label: string, camera: boolean) => (
    <label className={`btn ${className} pick`} htmlFor={id}>
      {camera && <CameraIcon />}
      <span>{label}</span>
      <input
        id={id}
        type="file"
        accept="image/jpeg,image/png"
        capture={camera ? 'environment' : undefined}
        aria-describedby={askForCrop ? 'crop-hint' : undefined}
        onClick={(e) => {
          if (cropId) return;
          e.preventDefault();
          setAskForCrop(true);
        }}
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ''; // so the same photo can be picked again
          if (file) onPhoto(file);
        }}
      />
    </label>
  );

  return (
    <div className="columns">
      <section className="card main-col">
        <ScreenTitle>{t.uploadTitle}</ScreenTitle>

        <div className="stack-s">
          <span id="crop-label" className="label">
            {t.cropLabel}
          </span>
          {classes ? (
            <div role="group" aria-labelledby="crop-label" className="chips">
              {classes.crops.map((c) => (
                <button
                  key={c.id}
                  className="btn chip"
                  aria-pressed={c.id === cropId}
                  onClick={() => {
                    onCrop(c.id);
                    setAskForCrop(false);
                  }}
                >
                  {c.name[lang]}
                </button>
              ))}
            </div>
          ) : (
            <SlowNote text={t.loadingCrops} slowText={t.waking} />
          )}
          {askForCrop && (
            <p id="crop-hint" role="alert" className="hint">
              {t.pickCropFirst}
            </p>
          )}
        </div>

        <div className="stack-s">
          <span className="label">{t.photoLabel}</span>
          <div className="photo-area">
            {picker('photo-camera', 'primary', t.takePhoto, true)}
            {picker('photo-gallery', 'outline', t.fromGallery, false)}
            <span className="note">{t.photoNote}</span>
          </div>
        </div>

        {classes?.sample && <p className="note">{t.uploadNote}</p>}
      </section>

      <div className="side-col">
        <section className="card">
          <h2>{t.tipsTitle}</h2>
          <Tips lang={lang} />
        </section>
        {classes?.sample && (
          <section className="card">
            <h2>{t.sampleTitle}</h2>
            <p className="note">{t.sampleNote}</p>
            <div className="chips">
              {samples.map((s) => (
                <button key={s.key} className="btn plain" onClick={() => onSample(s)}>
                  {s.label[lang]}
                </button>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

const CameraIcon = () => (
  <svg width="24" height="24" viewBox="0 0 44 44" fill="none" stroke="currentColor" strokeWidth="3" strokeLinejoin="round" aria-hidden="true">
    <path d="M8 15h6l3-4h10l3 4h6a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V17a2 2 0 0 1 2-2Z" />
    <circle cx="22" cy="25" r="6" />
  </svg>
);
