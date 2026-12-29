/** The name shown in the header and page titles. Also change it in index.html and vite.config.ts. */
export const APP_NAME = 'CropXphere';

/** Address of the server. Empty means the address the app itself came from, which is the normal case. */
export const API_URL: string = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '');

/** True only in the one-file preview, which shows saved answers. */
export const NO_SERVER = import.meta.env.VITE_NO_SERVER === '1';

/** Number and hours from https://mkisan.gov.in/Home/KCCFeature, checked 29 December 2026. */
export const HELPLINE = { display: '1800-180-1551', tel: '18001801551' };
