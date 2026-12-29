"""The answer format in docs/api-contract.md. The web app's copy is web/src/api/types.ts."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CauseType = Literal["fungal", "bacterial", "viral", "pest", "nutrient", "none"]


class Strict(BaseModel):
    """Refuses unknown fields, so a typo in the advice file is an error and not a missing dose."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Text(Strict):
    en: str = Field(min_length=1)
    ml: str = Field(min_length=1)


class Crop(Strict):
    id: str
    name: Text


class Disease(Strict):
    id: str
    name: Text
    cause_type: CauseType
    is_healthy: bool


class CropWithClasses(Crop):
    classes: list[Disease]


class HealthResponse(Strict):
    status: Literal["ok"] = "ok"
    model_version: str
    sample: bool


class ClassesResponse(Strict):
    sample: bool
    crops: list[CropWithClasses]


class OrganicOption(Strict):
    text: Text
    dose: str | None = Field(default=None, min_length=1)
    interval: str | None = Field(default=None, min_length=1)


class ChemicalOption(Strict):
    ingredient: str = Field(min_length=1)
    dose: str | None = Field(default=None, min_length=1)
    interval: str | None = Field(default=None, min_length=1)
    notes: Text | None = None


class Source(Strict):
    name: str = Field(min_length=1)
    edition: str | None = None
    page_or_url: str | None = None


class Review(Strict):
    reviewed_by: str | None = None
    review_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class Advice(Strict):
    organic: list[OrganicOption]
    chemical: list[ChemicalOption]
    safety: list[Text]
    source: Source | None
    review: Review


class Severity(Strict):
    level: Literal["early", "moderate", "severe"]
    lesion_area_pct: float
    scale_confirmed: bool


class Candidate(Strict):
    id: str
    name: Text
    confidence: float


class PredictResponse(Strict):
    status: Literal["ok", "uncertain", "not_a_leaf"]
    sample: bool
    model_version: str
    crop: Crop
    disease: Disease | None = None
    confidence: float | None = None
    top3: list[Candidate] = []
    severity: Severity | None = None
    leaf_image: str | None = None
    gradcam_image: str | None = None
    advice: Advice | None = None


class ErrorBody(Strict):
    code: Literal["invalid_image", "file_too_large", "unsupported_type", "unknown_crop", "invalid_point",
                  "server_error"]
    message: str


class ErrorResponse(Strict):
    error: ErrorBody
