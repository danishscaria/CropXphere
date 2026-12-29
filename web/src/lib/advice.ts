import type { Advice } from '../api/types';

/** Doses and chemicals may be shown only after a named expert has reviewed the entry. */
export const isReviewed = (advice: Advice) => Boolean(advice.review.reviewed_by?.trim());
