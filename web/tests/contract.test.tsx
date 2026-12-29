import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, test, vi } from 'vitest';
import saved from '../src/samples/answers.json';
import type { Advice, PredictResponse } from '../src/api/types';
import { AdviceCard } from '../src/components/AdviceCard';
import { strings } from '../src/i18n';

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.resetModules();
});

const answers = saved.answers as unknown as Record<string, PredictResponse>;

test.each(Object.entries(answers))('saved answer %s follows the contract', (_, r) => {
  expect(r.sample).toBe(true);
  const sick = r.status === 'ok' && !r.disease.is_healthy;
  expect(r.severity !== null).toBe(sick);
  expect(r.advice !== null).toBe(sick);
  expect(r.leaf_image !== null).toBe(sick);
  if (r.status !== 'ok') expect([r.disease, r.top3]).toEqual([null, []]);
  const items = [...(r.advice?.organic ?? []), ...(r.advice?.chemical ?? [])];
  for (const item of items) expect([item.dose, item.interval]).toEqual([null, null]);
});

test('every text exists in Malayalam', () => {
  for (const [key, value] of Object.entries(strings.ml)) {
    for (const line of [value].flat()) expect(line, key).toMatch(/[\u0D00-\u0D7F]/);
  }
});

describe('doses', () => {
  const advice = (reviewed_by: string | null): Advice => ({
    organic: [{ text: { en: 'ORGANIC', ml: 'ORGANIC' }, dose: 'TEST-DOSE-1', interval: null }],
    chemical: [{ ingredient: 'TEST-CHEMICAL', dose: 'TEST-DOSE-2', interval: null, notes: null }],
    safety: [],
    source: { name: 'Source', edition: null, page_or_url: null },
    review: { reviewed_by, review_date: null },
  });

  test('are hidden until a named expert has reviewed them', async () => {
    const { container } = render(<AdviceCard advice={advice(null)} lang="en" intro="" />);
    expect(container.textContent).not.toContain('TEST-DOSE');
    await userEvent.click(screen.getByRole('button', { name: 'Chemical' }));
    expect(container.textContent).not.toContain('TEST-');
  });

  test('are shown after review', async () => {
    const { container } = render(<AdviceCard advice={advice('A named expert')} lang="en" intro="" />);
    expect(container.textContent).toContain('TEST-DOSE-1');
    await userEvent.click(screen.getByRole('button', { name: 'Chemical' }));
    expect(container.textContent).toContain('TEST-DOSE-2');
  });
});

describe('with a server address set', () => {
  async function client(fetch: typeof globalThis.fetch) {
    vi.stubEnv('VITE_NO_SERVER', '');
    vi.stubEnv('VITE_API_URL', 'http://server.test/');
    vi.stubGlobal('fetch', fetch);
    vi.resetModules();
    return import('../src/api/client');
  }

  test('the photo and crop are sent to /predict', async () => {
    const fetch = vi.fn(async () => Response.json(answers.healthy));
    const { checkPhoto } = await client(fetch as never);
    await checkPhoto(new Blob(['x'], { type: 'image/jpeg' }), 'banana');
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://server.test/predict');
    const form = init.body as FormData;
    expect([...form.keys()]).toEqual(['image', 'crop']);
    expect(form.get('crop')).toBe('banana');
  });

  test('tapping the leaf checks the same photo again with that point', async () => {
    const fetch = vi.fn(async (url: string) =>
      Response.json(String(url).endsWith('/classes') ? saved.classes : answers.banana_leaf_spot),
    );
    await client(fetch as never);
    vi.doMock('../src/lib/image', () => ({ prepareImage: async (f: File) => f }));
    localStorage.clear();
    window.location.hash = '';
    window.scrollTo = () => {};
    URL.createObjectURL = () => 'blob:test';
    URL.revokeObjectURL = () => {};
    const { App } = await import('../src/App');
    const { createElement } = await import('react');
    const testing = await import('@testing-library/react');
    const user = userEvent.setup();
    testing.render(createElement(App));
    const t = strings.en;
    await user.click(await testing.screen.findByRole('button', { name: 'Banana' }));
    await user.upload(testing.screen.getByLabelText(t.fromGallery), new File(['x'], 'leaf.jpg', { type: 'image/jpeg' }));
    await user.click(await testing.screen.findByRole('button', { name: t.leafWrong }));
    const photo = testing.screen.getByRole('button', { name: t.tapLeaf });
    photo.getBoundingClientRect = () => ({ left: 100, top: 50, width: 200, height: 400 }) as DOMRect;
    testing.fireEvent.click(photo, { clientX: 150, clientY: 250, detail: 1 });
    await testing.screen.findByRole('button', { name: t.leafWrong });
    const form = (fetch.mock.calls.at(-1) as unknown as [string, RequestInit])[1].body as FormData;
    expect([form.get('leaf_x'), form.get('leaf_y'), form.get('crop')]).toEqual(['0.2500', '0.5000', 'banana']);
    expect(JSON.parse(localStorage.getItem('cropxphere.history.v1')!)).toHaveLength(1);
    testing.cleanup();
  });

  test.each([
    [Response.json({ error: { code: 'file_too_large', message: '' } }, { status: 413 }), 'file_too_large'],
    [new Response('<h1>Bad gateway</h1>', { status: 502 }), 'server_error'],
  ])('errors become codes the app can explain', async (response, code) => {
    const { getClasses } = await client(async () => response);
    await expect(getClasses()).rejects.toMatchObject({ code });
  });

  test('a lost connection has its own code', async () => {
    const { getClasses } = await client(async () => {
      throw new TypeError('Failed to fetch');
    });
    await expect(getClasses()).rejects.toMatchObject({ code: 'no_connection' });
  });
});
