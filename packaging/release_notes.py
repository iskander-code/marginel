"""Описание релиза из CHANGELOG.md: python packaging/release_notes.py [тег] [файл]

Останавливает релиз, если тег не совпал с core/version.py или версии нет в CHANGELOG.md.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.version import APP_VERSION


def notes(version: str, changelog: str) -> str:
    """Текст раздела «## версия — дата» до следующего раздела."""
    found = re.search(rf"^## {re.escape(version)}(?: [^\n]*)?\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    return found[1].strip() if found else ""


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else f"v{APP_VERSION}"
    if tag != f"v{APP_VERSION}":
        sys.exit(f"Tag {tag} does not match APP_VERSION {APP_VERSION} in core/version.py")
    text = notes(APP_VERSION, (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    if not text:
        sys.exit(f"CHANGELOG.md has no section for {APP_VERSION}")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
