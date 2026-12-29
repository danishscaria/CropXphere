import list from '../samples/samples.json';
import type { ClassesResponse, PredictResponse, Text } from './types';

/** A drawn picture that shows one kind of result. */
export interface Sample {
  key: string;
  image: string;
  crop: string;
  /** Tells the stand-in model what to answer. A trained model ignores it. */
  sample_answer: string | null;
  label: Text;
}

const urls = import.meta.glob<string>('../samples/*.jpg', { eager: true, query: '?url', import: 'default' });

export const samples: Sample[] = list.map((s) => ({ ...s, image: urls[`../samples/${s.image}`] }));

/** Answers saved from the server by `python -m api.make_samples`, for the preview without a server. */
export async function savedAnswers() {
  const file = await import('../samples/answers.json');
  return file.default as unknown as { classes: ClassesResponse; answers: Record<string, PredictResponse> };
}
