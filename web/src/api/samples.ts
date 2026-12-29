// Made-up answers in the contract's format, so the app can be built before the model is trained.
// The numbers are invented. No doses appear here, because doses may only come from an official source.

import type { Advice, ClassesResponse, Disease, OkResult, PredictResponse, Text } from './types';

const cls = (id: string, en: string, ml: string, cause_type: Disease['cause_type']): Disease => ({
  id,
  name: { en, ml },
  cause_type,
  is_healthy: cause_type === 'none',
});

const HEALTHY: [string, string] = ['Healthy leaf', 'ആരോഗ്യമുള്ള ഇല'];

export const sampleClasses: ClassesResponse = {
  crops: [
    {
      id: 'banana',
      name: { en: 'Banana', ml: 'വാഴ' },
      classes: [
        cls('banana_cordana', 'Cordana leaf spot', 'കോർഡാന ഇലപ്പുള്ളി', 'fungal'),
        cls('banana_healthy', ...HEALTHY, 'none'),
        cls('banana_pestalotiopsis', 'Pestalotiopsis leaf blight', 'പെസ്റ്റലോഷിയോപ്സിസ് ഇലകരിച്ചിൽ', 'fungal'),
        cls('banana_sigatoka', 'Sigatoka leaf spot', 'സിഗറ്റോക്ക ഇലപ്പുള്ളി', 'fungal'),
      ],
    },
    {
      id: 'mango',
      name: { en: 'Mango', ml: 'മാവ്' },
      classes: [
        cls('mango_anthracnose', 'Anthracnose', 'ആന്ത്രാക്നോസ്', 'fungal'),
        cls('mango_bacterial_canker', 'Bacterial canker', 'ബാക്ടീരിയൽ കാങ്കർ', 'bacterial'),
        cls('mango_cutting_weevil', 'Cutting weevil', 'കട്ടിങ് വീവിൽ', 'pest'),
        cls('mango_die_back', 'Die back', 'ഡൈ ബാക്ക്', 'fungal'),
        cls('mango_gall_midge', 'Gall midge', 'ഗാൾ മിഡ്ജ്', 'pest'),
        cls('mango_healthy', ...HEALTHY, 'none'),
        cls('mango_powdery_mildew', 'Powdery mildew', 'പൗഡറി മിൽഡ്യൂ', 'fungal'),
        cls('mango_sooty_mould', 'Sooty mould', 'സൂട്ടി മോൾഡ്', 'fungal'),
      ],
    },
  ],
};

const crop = (id: string) => {
  const { classes: _classes, ...rest } = sampleClasses.crops.find((c) => c.id === id)!;
  return rest;
};
const disease = (id: string) => sampleClasses.crops.flatMap((c) => c.classes).find((d) => d.id === id)!;
const top3 = (...rows: [string, number][]): OkResult['top3'] =>
  rows.map(([id, confidence]) => ({ id, name: disease(id).name, confidence }));

// General wording from the LeafCare design. It has not been reviewed by an expert.
const sampleAdvice = (organic: Text[]): Advice => ({
  organic: organic.map((text) => ({ text, dose: null, interval: null })),
  chemical: [],
  safety: [
    {
      en: 'Wear gloves, a mask and full-sleeve clothes while spraying.',
      ml: 'സ്പ്രേ ചെയ്യുമ്പോൾ കയ്യുറ, മാസ്ക്, നീളക്കൈ വസ്ത്രം എന്നിവ ധരിക്കുക.',
    },
    {
      en: 'Keep sprays away from children, animals and water sources.',
      ml: 'സ്പ്രേ കുട്ടികൾ, മൃഗങ്ങൾ, ജലസ്രോതസ്സുകൾ എന്നിവയിൽ നിന്ന് അകറ്റി വയ്ക്കുക.',
    },
  ],
  source: { name: 'KAU Package of Practices', edition: null, page_or_url: null },
  review: { reviewed_by: null, review_date: null },
});

const removeLeaves: Text = {
  en: 'Remove badly affected leaves and destroy them away from the field.',
  ml: 'ഗുരുതരമായി ബാധിച്ച ഇലകൾ നീക്കം ചെയ്ത് തോട്ടത്തിൽ നിന്ന് അകലെ നശിപ്പിക്കുക.',
};

const common = { sample: true, model_version: 'sample' };
const noAnswer = { disease: null, top3: [] as [], severity: null, gradcam_image: null, advice: null };

/** A spot is [left %, top %, size %] on the picture. */
type Spot = [number, number, number];

export interface Sample {
  key: string;
  label: Text;
  picture: 'leaf' | 'cup';
  spots: Spot[];
  heat: Spot[];
  response: PredictResponse;
}

export const samples: Sample[] = [
  {
    key: 'banana_sigatoka',
    label: { en: 'Banana leaf spot', ml: 'വാഴ ഇലപ്പുള്ളി' },
    picture: 'leaf',
    spots: [[48, 30, 6], [56, 46, 5], [44, 58, 4]],
    heat: [[48, 32, 28], [56, 46, 24]],
    response: {
      ...common,
      status: 'ok',
      crop: crop('banana'),
      disease: disease('banana_sigatoka'),
      confidence: 0.88,
      top3: top3(['banana_sigatoka', 0.88], ['banana_cordana', 0.07], ['banana_healthy', 0.03]),
      severity: { level: 'early', lesion_area_pct: 6, scale_confirmed: false },
      gradcam_image: null,
      advice: sampleAdvice([removeLeaves]),
    },
  },
  {
    key: 'mango_anthracnose',
    label: { en: 'Mango anthracnose', ml: 'മാവ് ആന്ത്രാക്നോസ്' },
    picture: 'leaf',
    spots: [[38, 35, 16], [56, 48, 18], [45, 64, 13], [62, 30, 11], [33, 55, 10]],
    heat: [[40, 38, 40], [56, 50, 44], [46, 64, 34], [62, 30, 28]],
    response: {
      ...common,
      status: 'ok',
      crop: crop('mango'),
      disease: disease('mango_anthracnose'),
      confidence: 0.91,
      top3: top3(['mango_anthracnose', 0.91], ['mango_powdery_mildew', 0.05], ['mango_healthy', 0.03]),
      severity: { level: 'severe', lesion_area_pct: 41, scale_confirmed: false },
      gradcam_image: null,
      advice: sampleAdvice([removeLeaves]),
    },
  },
  {
    key: 'mango_gall_midge',
    label: { en: 'Mango pest damage', ml: 'മാവ് കീടബാധ' },
    picture: 'leaf',
    spots: [[44, 38, 7], [58, 52, 8], [40, 62, 6], [60, 34, 6], [50, 74, 6]],
    heat: [[44, 38, 30], [58, 52, 34], [42, 64, 26]],
    response: {
      ...common,
      status: 'ok',
      crop: crop('mango'),
      disease: disease('mango_gall_midge'),
      confidence: 0.84,
      top3: top3(['mango_gall_midge', 0.84], ['mango_anthracnose', 0.09], ['mango_bacterial_canker', 0.04]),
      severity: { level: 'moderate', lesion_area_pct: 18, scale_confirmed: false },
      gradcam_image: null,
      advice: sampleAdvice([]),
    },
  },
  {
    key: 'healthy',
    label: { en: 'Healthy leaf', ml: 'ആരോഗ്യമുള്ള ഇല' },
    picture: 'leaf',
    spots: [],
    heat: [],
    response: {
      ...common,
      status: 'ok',
      crop: crop('banana'),
      disease: disease('banana_healthy'),
      confidence: 0.97,
      top3: top3(['banana_healthy', 0.97], ['banana_cordana', 0.02], ['banana_sigatoka', 0.01]),
      severity: null,
      gradcam_image: null,
      advice: null,
    },
  },
  {
    key: 'uncertain',
    label: { en: 'Blurry photo', ml: 'മങ്ങിയ ഫോട്ടോ' },
    picture: 'leaf',
    spots: [[46, 40, 12], [57, 56, 10]],
    heat: [],
    response: { ...common, ...noAnswer, status: 'uncertain', crop: crop('mango'), confidence: 0.46 },
  },
  {
    key: 'not_a_leaf',
    label: { en: 'Not a leaf', ml: 'ഇലയല്ലാത്ത ഫോട്ടോ' },
    picture: 'cup',
    spots: [],
    heat: [],
    response: { ...common, ...noAnswer, status: 'not_a_leaf', crop: crop('banana'), confidence: null },
  },
];

/** The answer an uploaded photo gets while there is no server: always the same one for each crop. */
const sampleForCrop: Record<string, string> = { banana: 'banana_sigatoka', mango: 'mango_anthracnose' };

export const findSample = (key: string) => samples.find((s) => s.key === key)!;
export const sampleKeyForCrop = (cropId: string) => sampleForCrop[cropId];

/** Draws a heat layer like the one the server will send: colours on a transparent background. */
export function drawHeat(heat: Spot[]): string | null {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 224;
  const ctx = canvas.getContext('2d');
  if (!ctx || heat.length === 0) return null;
  for (const [x, y, size] of heat) {
    const [cx, cy, r] = [x * 2.24, y * 2.24, size * 1.12];
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, 'rgba(235,40,20,0.78)');
    g.addColorStop(0.45, 'rgba(255,160,0,0.5)');
    g.addColorStop(0.9, 'rgba(255,235,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
  return canvas.toDataURL('image/png').split(',')[1];
}
