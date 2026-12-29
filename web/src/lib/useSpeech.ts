import { useCallback, useEffect, useRef, useState } from 'react';
import type { Lang } from '../api/types';

const synth = typeof window !== 'undefined' ? window.speechSynthesis : undefined;

/** Reads text aloud with the phone's own voices. Many phones have no Malayalam voice. */
export function useSpeech(lang: Lang) {
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>(() => synth?.getVoices() ?? []);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => {
    if (!synth) return;
    const update = () => setVoices(synth.getVoices());
    synth.addEventListener?.('voiceschanged', update);
    return () => synth.removeEventListener?.('voiceschanged', update);
  }, []);

  const stop = useCallback(() => {
    clearTimeout(timer.current);
    synth?.cancel();
    setPlaying(false);
  }, []);

  // Stop when the language changes or the screen closes.
  useEffect(() => {
    setFailed(false);
    return stop;
  }, [lang, stop]);

  const voice = voices.find((v) => v.lang.toLowerCase().startsWith(lang));
  const missing = !synth || failed || (voices.length > 0 && !voice);

  const play = (text: string) => {
    if (!synth) return;
    synth.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang === 'ml' ? 'ml-IN' : 'en-IN';
    if (voice) u.voice = voice;
    u.onstart = () => clearTimeout(timer.current);
    u.onend = () => setPlaying(false);
    u.onerror = (e) => {
      clearTimeout(timer.current);
      setPlaying(false);
      if (e.error !== 'canceled' && e.error !== 'interrupted') setFailed(true);
    };
    setPlaying(true);
    synth.speak(u);
    // Some browsers stay silent without reporting an error.
    timer.current = setTimeout(() => {
      stop();
      setFailed(true);
    }, 4000);
  };

  return { playing, missing, play, stop };
}
