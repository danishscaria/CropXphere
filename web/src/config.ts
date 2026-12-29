/** The name shown in the header and page titles. Also change it in index.html and vite.config.ts. */
export const APP_NAME = 'CropXphere';

/** Address of the FastAPI server. When it is empty, the app runs on sample answers. */
export const API_URL: string = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '');

export const SAMPLE_MODE = API_URL === '';

/** Number and hours from https://mkisan.gov.in/Home/KCCFeature, checked 29 December 2026. */
export const HELPLINE = { display: '1800-180-1551', tel: '18001801551' };
