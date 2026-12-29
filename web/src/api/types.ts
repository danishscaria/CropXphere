// The shapes in docs/api-contract.md. Change both together.

export type Lang = 'en' | 'ml';
export type Text = Record<Lang, string>;

export type CauseType = 'fungal' | 'bacterial' | 'viral' | 'pest' | 'nutrient' | 'none';

export interface Crop {
  id: string;
  name: Text;
}

export interface Disease {
  id: string;
  name: Text;
  cause_type: CauseType;
  is_healthy: boolean;
}

export interface ClassesResponse {
  /** True while the server runs a stand-in model with made-up answers. */
  sample: boolean;
  crops: (Crop & { classes: Disease[] })[];
}

export interface Severity {
  level: 'early' | 'moderate' | 'severe';
  lesion_area_pct: number;
  scale_confirmed: boolean;
}

export interface Advice {
  organic: { text: Text; dose: string | null; interval: string | null }[];
  chemical: { ingredient: string; dose: string | null; interval: string | null; notes: Text | null }[];
  safety: Text[];
  source: { name: string; edition: string | null; page_or_url: string | null } | null;
  review: { reviewed_by: string | null; review_date: string | null };
}

/** Where the farmer tapped the leaf, from 0 to 1 across and down the photo. */
export interface Point {
  x: number;
  y: number;
}

interface Common {
  sample: boolean;
  model_version: string;
  crop: Crop;
}

export interface OkResult extends Common {
  status: 'ok';
  disease: Disease;
  confidence: number;
  top3: { id: string; name: Text; confidence: number }[];
  severity: Severity | null;
  /** See-through picture: dark over what isn't the leaf, pink over the damage. */
  leaf_image: string | null;
  gradcam_image: string | null;
  advice: Advice | null;
}

interface NoAnswer extends Common {
  disease: null;
  top3: [];
  severity: null;
  leaf_image: null;
  gradcam_image: null;
  advice: null;
}

export interface UncertainResult extends NoAnswer {
  status: 'uncertain';
  confidence: number;
}

export interface NotALeafResult extends NoAnswer {
  status: 'not_a_leaf';
  confidence: null;
}

export type PredictResponse = OkResult | UncertainResult | NotALeafResult;

export type ServerErrorCode =
  | 'invalid_image'
  | 'file_too_large'
  | 'unsupported_type'
  | 'unknown_crop'
  | 'invalid_point'
  | 'server_error';

/** `no_connection` is raised by the app itself when the server can't be reached. */
export type ErrorCode = ServerErrorCode | 'no_connection';

export class ApiError extends Error {
  constructor(public code: ErrorCode, message: string = code) {
    super(message);
  }
}
