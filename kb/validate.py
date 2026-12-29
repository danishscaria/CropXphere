"""Checks the advice file.

    python -m kb.validate             the rules that always apply
    python -m kb.validate --release   also demands reviewed advice for every disease
"""
import sys

from pydantic import ValidationError

from api import knowledge
from api.settings import from_env


def main() -> int:
    try:
        kb = knowledge.load(from_env().knowledge_base)
    except (ValidationError, ValueError) as e:
        print(e)
        return 1
    found = knowledge.problems(kb, release="--release" in sys.argv)
    for line in found:
        print("-", line)
    print(f"{len(kb.classes)} classes checked, {len(found)} problems found.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
