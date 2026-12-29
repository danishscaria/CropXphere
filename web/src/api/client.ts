import { API_URL, SAMPLE_MODE } from '../config';
import { drawHeat, findSample, sampleClasses, sampleKeyForCrop } from './samples';
import { ApiError, type ClassesResponse, type PredictResponse, type ServerErrorCode } from './types';

const TIMEOUT_MS = 60_000;
const SAMPLE_DELAY_MS = import.meta.env.MODE === 'test' ? 300 : 2_600;

const KNOWN_CODES: ServerErrorCode[] = [
  'invalid_image',
  'file_too_large',
  'unsupported_type',
  'unknown_crop',
  'server_error',
];

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  const signal = init.signal ? AbortSignal.any([init.signal, timeout]) : timeout;
  let res: Response;
  try {
    res = await fetch(API_URL + path, { ...init, signal });
  } catch (e) {
    if (init.signal?.aborted) throw e; // the person pressed Cancel
    throw new ApiError('no_connection', String(e));
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const code = body?.error?.code;
    throw new ApiError(KNOWN_CODES.includes(code) ? code : 'server_error', body?.error?.message);
  }
  if (body === null) throw new ApiError('server_error', 'The answer was not JSON');
  return body as T;
}

function wait(ms: number, signal?: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(resolve, ms);
    signal?.addEventListener('abort', () => {
      clearTimeout(timer);
      reject(signal.reason);
    });
  });
}

export async function getClasses(): Promise<ClassesResponse> {
  return SAMPLE_MODE ? sampleClasses : request('/classes');
}

export async function predict(image: Blob, cropId: string, signal?: AbortSignal): Promise<PredictResponse> {
  if (SAMPLE_MODE) return predictSample(sampleKeyForCrop(cropId), signal);
  const form = new FormData();
  form.append('image', image, 'leaf.jpg');
  form.append('crop', cropId);
  return request('/predict', { method: 'POST', body: form, signal });
}

export async function predictSample(key: string, signal?: AbortSignal): Promise<PredictResponse> {
  await wait(SAMPLE_DELAY_MS, signal);
  const { response, heat } = findSample(key);
  return response.status === 'ok' ? { ...response, gradcam_image: drawHeat(heat) } : response;
}
