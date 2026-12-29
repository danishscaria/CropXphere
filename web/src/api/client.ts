import { API_URL, NO_SERVER } from '../config';
import { samples, savedAnswers, type Sample } from './samples';
import { ApiError, type ClassesResponse, type Point, type PredictResponse, type ServerErrorCode } from './types';

// A free host can need about a minute to wake up.
const TIMEOUT_MS = 90_000;
const NO_SERVER_DELAY_MS = import.meta.env.MODE === 'test' ? 300 : 2_600;

const KNOWN_CODES: ServerErrorCode[] = [
  'invalid_image',
  'file_too_large',
  'unsupported_type',
  'unknown_crop',
  'invalid_point',
  'server_error',
];

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  // One signal for both Cancel and the time limit.
  const control = new AbortController();
  const cancel = () => control.abort();
  if (init.signal?.aborted) cancel();
  init.signal?.addEventListener('abort', cancel);
  const timer = setTimeout(cancel, TIMEOUT_MS);
  try {
    const res = await fetch(API_URL + path, { ...init, signal: control.signal });
    const text = await res.text();
    let body;
    try {
      body = JSON.parse(text);
    } catch {
      throw new ApiError('server_error', 'The answer was not JSON');
    }
    if (!res.ok) {
      const code = body?.error?.code;
      throw new ApiError(KNOWN_CODES.includes(code) ? code : 'server_error', body?.error?.message);
    }
    return body as T;
  } catch (e) {
    throw e instanceof ApiError ? e : new ApiError('no_connection', String(e));
  } finally {
    clearTimeout(timer);
    init.signal?.removeEventListener('abort', cancel);
  }
}

export async function getClasses(): Promise<ClassesResponse> {
  return NO_SERVER ? (await savedAnswers()).classes : request('/classes');
}

export async function checkPhoto(image: Blob, cropId: string, signal?: AbortSignal, tap?: Point): Promise<PredictResponse> {
  if (NO_SERVER) return savedAnswer(samples.find((s) => s.crop === cropId)!);
  return send(image, cropId, null, signal, tap);
}

/** Sends the drawn picture through the same steps as a real photo. */
export async function checkSample(sample: Sample, signal?: AbortSignal): Promise<PredictResponse> {
  if (NO_SERVER) return savedAnswer(sample);
  const image = await fetch(sample.image, { signal })
    .then((r) => r.blob())
    .catch((e) => {
      throw new ApiError('no_connection', String(e));
    });
  return send(image, sample.crop, sample.sample_answer, signal);
}

function send(image: Blob, cropId: string, sampleAnswer: string | null, signal?: AbortSignal, tap?: Point) {
  const form = new FormData();
  form.append('image', image, 'leaf.jpg');
  form.append('crop', cropId);
  if (sampleAnswer) form.append('sample_answer', sampleAnswer);
  if (tap) {
    form.append('leaf_x', tap.x.toFixed(4));
    form.append('leaf_y', tap.y.toFixed(4));
  }
  return request<PredictResponse>('/predict', { method: 'POST', body: form, signal });
}

async function savedAnswer(sample: Sample): Promise<PredictResponse> {
  await new Promise((done) => setTimeout(done, NO_SERVER_DELAY_MS));
  return (await savedAnswers()).answers[sample.key];
}
