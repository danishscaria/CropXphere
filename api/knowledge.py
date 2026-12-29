"""Reads kb/knowledge_base.json: the crops, the diseases and the advice for each one."""
import json
from pathlib import Path

from .schemas import Advice, CauseType, Crop, CropWithClasses, Disease, Strict, Text


class Entry(Strict):
    """One disease, pest or healthy class."""
    crop: str
    name: Text
    cause_type: CauseType
    advice: Advice | None  # None for healthy leaves


class KnowledgeBase(Strict):
    crops: list[Crop]
    classes: dict[str, Entry]

    def crop(self, crop_id: str) -> Crop | None:
        return next((c for c in self.crops if c.id == crop_id), None)

    def class_ids(self, crop_id: str) -> list[str]:
        return [i for i, e in self.classes.items() if e.crop == crop_id]

    def disease(self, class_id: str) -> Disease:
        e = self.classes[class_id]
        return Disease(id=class_id, name=e.name, cause_type=e.cause_type, is_healthy=e.cause_type == "none")

    def crops_with_classes(self) -> list[CropWithClasses]:
        return [
            CropWithClasses(id=c.id, name=c.name, classes=[self.disease(i) for i in self.class_ids(c.id)])
            for c in self.crops
        ]

    def advice_to_show(self, class_id: str) -> Advice | None:
        """The advice as the farmer may see it. Without a named reviewer, no chemical and no dose leaves the server."""
        advice = self.classes[class_id].advice
        if advice is None or advice.review.reviewed_by:
            return advice
        return advice.model_copy(update={
            "chemical": [],
            "organic": [o.model_copy(update={"dose": None, "interval": None}) for o in advice.organic],
        })


def load(path: Path) -> KnowledgeBase:
    return KnowledgeBase.model_validate(json.loads(path.read_text(encoding="utf-8")))


def problems(kb: KnowledgeBase, release: bool = False) -> list[str]:
    """Everything wrong with the file. `release` also demands reviewed advice for every disease."""
    found = []
    crop_ids = {c.id for c in kb.crops}
    for class_id, entry in kb.classes.items():
        def bad(message: str):
            found.append(f"{class_id}: {message}")

        if entry.crop not in crop_ids:
            bad(f"crop '{entry.crop}' is not in the crops list")
        if not class_id.startswith(f"{entry.crop}_"):
            bad(f"the id must start with '{entry.crop}_'")
        advice = entry.advice
        if entry.cause_type == "none":
            if advice:
                bad("a healthy leaf must have no advice")
            continue
        if advice is None:
            bad("advice is missing")
            continue

        text = advice.model_dump_json().upper()
        if "TODO" in text or "TBD" in text:
            bad("contains TODO or TBD. Use null for something you don't have yet")

        s, r = advice.source, advice.review
        source_ok = bool(s and s.edition and s.page_or_url)
        review_ok = bool(r.reviewed_by and r.review_date)
        has_dose = bool(advice.chemical) or any(o.dose or o.interval for o in advice.organic)
        if has_dose and not source_ok:
            bad("has a chemical or dose, but the source needs a name, edition and page or link")
        if has_dose and not review_ok:
            bad("has a chemical or dose, but no named reviewer with a review date")
        if r.reviewed_by and not source_ok:
            bad("is marked as reviewed, but the source needs a name, edition and page or link")
        if bool(r.reviewed_by) != bool(r.review_date):
            bad("needs both a reviewer name and a review date, or neither")
        if release and not (source_ok and review_ok):
            bad("has not been reviewed yet")

    for crop_id in crop_ids:
        if not any(kb.classes[i].cause_type == "none" for i in kb.class_ids(crop_id)):
            found.append(f"{crop_id}: has no healthy class")
    return found
