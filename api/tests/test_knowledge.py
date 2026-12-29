"""The dose rule: nothing is shown without a full source and a named reviewer."""
import copy
import json

import pytest
from pydantic import ValidationError

from api.knowledge import KnowledgeBase, load, problems
from api.main import create_app
from api.settings import Settings

FILE = Settings().knowledge_base
SOURCE = {"name": "Test source", "edition": "Test edition", "page_or_url": "p. 1"}
REVIEW = {"reviewed_by": "Test reviewer", "review_date": "2026-01-01"}
CHEMICAL = [{"ingredient": "TEST-CHEMICAL", "dose": "TEST-DOSE", "interval": None, "notes": None}]


@pytest.fixture
def raw():
    return json.loads(FILE.read_text(encoding="utf-8"))


def with_advice(raw, **changes) -> KnowledgeBase:
    raw = copy.deepcopy(raw)
    raw["classes"]["banana_sigatoka"]["advice"].update(changes)
    return KnowledgeBase.model_validate(raw)


def test_the_real_file_is_valid_and_has_no_doses_yet():
    kb = load(FILE)
    assert problems(kb) == []
    assert len(problems(kb, release=True)) == 10  # ten diseases and pests, none reviewed
    assert '"dose":"' not in kb.model_dump_json()


def test_a_dose_needs_a_source_and_a_reviewer(raw):
    assert len(problems(with_advice(raw, chemical=CHEMICAL))) == 2
    assert len(problems(with_advice(raw, chemical=CHEMICAL, source=SOURCE))) == 1
    assert len(problems(with_advice(raw, chemical=CHEMICAL, review=REVIEW))) == 2
    assert problems(with_advice(raw, chemical=CHEMICAL, source=SOURCE, review=REVIEW)) == []


def test_unreviewed_chemicals_and_doses_never_leave_the_server(raw):
    organic = [{"text": {"en": "a", "ml": "b"}, "dose": "TEST-DOSE", "interval": "TEST-DOSE"}]
    kb = with_advice(raw, chemical=CHEMICAL, organic=organic, source=SOURCE)
    assert "TEST-" not in kb.advice_to_show("banana_sigatoka").model_dump_json()
    kb = with_advice(raw, chemical=CHEMICAL, organic=organic, source=SOURCE, review=REVIEW)
    assert kb.advice_to_show("banana_sigatoka").chemical[0].dose == "TEST-DOSE"


def test_mistakes_in_the_file_are_caught(raw):
    assert problems(with_advice(raw, safety=[{"en": "TODO", "ml": "TODO"}]))
    with pytest.raises(ValidationError):  # Malayalam missing
        with_advice(raw, safety=[{"en": "text", "ml": ""}])
    with pytest.raises(ValidationError):  # misspelled field
        with_advice(raw, chemical=[{"ingredient": "x", "dosage": "y"}])


def test_the_server_refuses_to_start_with_a_bad_file(raw, tmp_path, settings):
    from dataclasses import replace
    raw["classes"]["banana_sigatoka"]["advice"]["chemical"] = CHEMICAL
    bad = tmp_path / "kb.json"
    bad.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(RuntimeError, match="no named reviewer"):
        create_app(replace(settings, knowledge_base=bad))
