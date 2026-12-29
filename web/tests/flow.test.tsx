// The main flow, in both languages, on sample answers.
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { App } from '../src/App';
import type { Lang } from '../src/api/types';
import { strings } from '../src/i18n';

// jsdom can't decode pictures.
vi.mock('../src/lib/image', () => ({ prepareImage: async (f: File) => f }));

const LONG = { timeout: 5000 };

beforeEach(() => {
  localStorage.clear();
  window.location.hash = '';
  URL.createObjectURL = () => 'blob:test';
  URL.revokeObjectURL = () => {};
  HTMLCanvasElement.prototype.getContext = (() => null) as never;
  window.scrollTo = () => {};
});
afterEach(cleanup);

async function openIn(lang: Lang) {
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole('button', { name: lang === 'ml' ? 'മലയാളം' : 'English' }));
  return { user, t: strings[lang] };
}
const button = (name: string) => screen.findByRole('button', { name }, LONG);
const heading = (name: string) => screen.findByRole('heading', { name }, LONG);

const names = {
  en: { crop: 'Banana', disease: 'Sigatoka leaf spot', blurry: 'Blurry photo', notLeaf: 'Not a leaf', healthy: 'Healthy leaf' },
  ml: { crop: 'വാഴ', disease: 'സിഗറ്റോക്ക ഇലപ്പുള്ളി', blurry: 'മങ്ങിയ ഫോട്ടോ', notLeaf: 'ഇലയല്ലാത്ത ഫോട്ടോ', healthy: 'ആരോഗ്യമുള്ള ഇല' },
};

for (const lang of ['en', 'ml'] as const) {
  const n = names[lang];

  test(`${lang}: crop, photo, result, advice and history`, async () => {
    const { user, t } = await openIn(lang);
    expect(screen.getByText(t.sampleBanner)).toBeTruthy();

    await user.click(await button(n.crop));
    await user.upload(screen.getByLabelText(t.fromGallery), new File(['x'], 'leaf.jpg', { type: 'image/jpeg' }));
    await heading(t.analyzing);
    await heading(n.disease);
    expect(screen.getByText(t.sampleResultOwnPhoto)).toBeTruthy();
    expect(screen.getByText('88%', { selector: '.meter span' })).toBeTruthy();

    await user.click(await button(t.chemical));
    expect(screen.getByText(t.pending)).toBeTruthy();
    expect(screen.getByText(t.reviewPending)).toBeTruthy();

    await user.click(await button(t.tabHistory));
    await user.click(await screen.findByRole('button', { name: new RegExp(n.disease) }));
    await heading(n.disease);
    expect(screen.getByText(t.photoNotKept)).toBeTruthy();
  });

  test(`${lang}: "not sure", "not a leaf" and healthy show no treatment`, async () => {
    const { user, t } = await openIn(lang);
    for (const [sample, title] of [
      [n.blurry, t.unsureTitle],
      [n.notLeaf, t.notLeafTitle],
      [n.healthy, t.healthyTitle],
    ]) {
      await user.click(await button(sample));
      await heading(title);
      expect(screen.queryByText(t.advice)).toBeNull();
      expect(screen.queryByText(t.severity)).toBeNull();
      if (title !== t.healthyTitle) expect(screen.getByRole('link', { name: /1800-180-1551/ })).toBeTruthy();
      await user.click(await button(t.tabCheck));
    }
  });
}

test('a photo cannot be added before a crop is chosen', async () => {
  const { user, t } = await openIn('en');
  await button('Banana');
  await user.click(screen.getByLabelText(t.fromGallery));
  expect(screen.getByRole('alert').textContent).toBe(t.pickCropFirst);
});

test('changing language keeps the result on screen', async () => {
  const { user } = await openIn('en');
  await user.click(await button('Mango anthracnose'));
  await heading('Anthracnose');
  await user.click(await button('മലയാളം'));
  await heading('ആന്ത്രാക്നോസ്');
});

test('Cancel goes back to the start and saves nothing', async () => {
  const { user, t } = await openIn('en');
  await user.click(await button('Healthy leaf'));
  await user.click(await button(t.cancel));
  await heading(t.uploadTitle);
  await new Promise((r) => setTimeout(r, 600));
  await waitFor(() => heading(t.uploadTitle));
  await user.click(await button(t.tabHistory));
  expect(screen.getByText(t.histEmpty)).toBeTruthy();
});
