import { useCallback, useEffect, useRef, useState } from 'react';
import { checkPhoto, checkSample, getClasses } from './api/client';
import type { Sample } from './api/samples';
import { ApiError, type ClassesResponse, type ErrorCode, type Lang, type Point, type PredictResponse } from './api/types';
import { About } from './components/About';
import { Checking } from './components/Checking';
import { History } from './components/History';
import { Result, type Origin } from './components/Result';
import { HelpCard, ScreenTitle, texts } from './components/shared';
import { Start } from './components/Start';
import { APP_NAME, NO_SERVER } from './config';
import { prepareImage } from './lib/image';
import { addToHistory, clearHistory, loadHistory, loadLang, saveLang } from './lib/storage';
import { useHash } from './lib/useHash';

type Failure = { code: ErrorCode; retry: () => void };
type Shown = { result: PredictResponse; origin: Origin; onTapLeaf?: (tap: Point) => void };

export function App() {
  const [lang, setLang] = useState<Lang>(loadLang);
  const [hash, go] = useHash();
  const [classes, setClasses] = useState<ClassesResponse | null>(null);
  const [cropId, setCropId] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [shown, setShown] = useState<Shown | null>(null);
  const [history, setHistory] = useState(loadHistory);
  const running = useRef<AbortController>(null);
  const { t, error } = texts(lang);

  useEffect(() => {
    document.documentElement.lang = lang;
    saveLang(lang);
  }, [lang]);

  const loadClasses = useCallback(() => {
    setFailure(null);
    getClasses().then(
      setClasses,
      (e) => setFailure({ code: codeOf(e), retry: loadClasses }),
    );
  }, []);
  useEffect(loadClasses, [loadClasses]);

  // Free the photo's memory once another result replaces it.
  useEffect(() => {
    const origin = shown?.origin;
    return () => {
      if (origin?.from === 'photo') URL.revokeObjectURL(origin.url);
    };
  }, [shown]);

  async function run(work: (signal: AbortSignal) => Promise<Shown>, replace = false) {
    running.current?.abort();
    const control = new AbortController();
    running.current = control;
    setFailure(null);
    setChecking(true);
    try {
      const next = await work(control.signal);
      if (control.signal.aborted) return;
      setShown(next);
      setHistory((list) => addToHistory(list, next.result, replace));
      go('result');
    } catch (e) {
      if (control.signal.aborted) return;
      setFailure({ code: codeOf(e), retry: () => run(work, replace) });
    }
    setChecking(false);
  }

  const onPhoto = (file: File, crop: string) =>
    run(async (signal) => check(await prepareImage(file), crop, signal));

  async function check(image: Blob, crop: string, signal: AbortSignal, tap?: Point): Promise<Shown> {
    const result = await checkPhoto(image, crop, signal, tap);
    return {
      result,
      origin: { from: 'photo', url: URL.createObjectURL(image) },
      // The same photo again, now with the leaf pointed out. It takes the first result's place in the history.
      onTapLeaf: NO_SERVER ? undefined : (point) => run((s) => check(image, crop, s, point), true),
    };
  }

  const onSample = (sample: Sample) =>
    run(async (signal) => ({
      result: await checkSample(sample, signal),
      origin: { from: 'sample', url: sample.image },
    }));

  function goTo(screen: '' | 'history' | 'about') {
    running.current?.abort();
    setChecking(false);
    if (classes) setFailure(null);
    go(screen);
  }

  const screen = hash === 'history' || hash === 'about' ? hash : hash === 'result' && shown ? 'result' : 'check';

  let content;
  if (screen === 'history') {
    content = (
      <History
        lang={lang}
        entries={history}
        onClear={() => setHistory(clearHistory())}
        onOpen={(entry) => {
          setShown({ result: entry.result, origin: { from: 'history' } });
          go('result');
        }}
      />
    );
  } else if (screen === 'about') {
    content = <About lang={lang} />;
  } else if (checking) {
    content = <Checking lang={lang} onCancel={() => goTo('')} />;
  } else if (failure) {
    content = (
      <div className="narrow stack">
        <section className="card warn" role="alert">
          <ScreenTitle>{t.errorTitle}</ScreenTitle>
          <p>{error[failure.code]}</p>
          <div className="chips">
            {['no_connection', 'server_error'].includes(failure.code) && (
              <button className="btn primary" onClick={failure.retry}>
                {t.tryAgain}
              </button>
            )}
            {classes && (
              <button className="btn plain" onClick={() => goTo('')}>
                {t.back}
              </button>
            )}
          </div>
        </section>
        <HelpCard lang={lang} />
      </div>
    );
  } else if (screen === 'result' && shown) {
    content = (
      <Result lang={lang} {...shown} onAgain={() => goTo('')} onHistory={() => goTo('history')} />
    );
  } else {
    content = (
      <Start
        lang={lang}
        classes={classes}
        cropId={cropId}
        onCrop={setCropId}
        onPhoto={(file) => cropId && onPhoto(file, cropId)}
        onSample={onSample}
      />
    );
  }

  const tab = (name: '' | 'history' | 'about', label: string, on: boolean) => (
    <button className="btn tab" aria-current={on ? 'page' : undefined} onClick={() => goTo(name)}>
      {label}
    </button>
  );

  return (
    <>
      <header>
        <div className="bar-top">
          <Logo />
          <div className="brand">
            <span>{APP_NAME}</span>
            <span>{t.tagline}</span>
          </div>
          <div role="group" aria-label="Language / ഭാഷ" className="switch">
            <button className="btn" lang="en" aria-pressed={lang === 'en'} onClick={() => setLang('en')}>
              English
            </button>
            <button className="btn" lang="ml" aria-pressed={lang === 'ml'} onClick={() => setLang('ml')}>
              മലയാളം
            </button>
          </div>
        </div>
        <nav aria-label={t.sections}>
          {tab('', t.tabCheck, screen === 'check' || screen === 'result')}
          {tab('history', t.tabHistory, screen === 'history')}
          {tab('about', t.tabAbout, screen === 'about')}
        </nav>
      </header>
      {classes?.sample && (
        <div className="banner">
          <p>{t.sampleBanner}</p>
        </div>
      )}
      <main>{content}</main>
      <footer>
        <p>{t.disclaimer}</p>
      </footer>
    </>
  );
}

const codeOf = (e: unknown): ErrorCode => (e instanceof ApiError ? e.code : 'server_error');

const Logo = () => (
  <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">
    <rect width="34" height="34" rx="9" fill="var(--accent)" />
    <path d="M17 7C25 9 27 19 17 27 7 19 9 9 17 7Z" fill="#fff" />
    <path d="M17 27V13" stroke="var(--accent)" strokeWidth="1.6" />
  </svg>
);
