import { useEffect, useState } from 'react';

const read = () => window.location.hash.slice(1);

/** The current screen lives in the address (#history), so the phone's Back button works. */
export function useHash() {
  const [hash, setHash] = useState(read);
  useEffect(() => {
    const update = () => setHash(read());
    window.addEventListener('hashchange', update);
    return () => window.removeEventListener('hashchange', update);
  }, []);
  const go = (next: string) => {
    window.location.hash = next;
    setHash(next);
  };
  return [hash, go] as const;
}
