"""Находит в коде все строки интерфейса и сверяет их со словарями."""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.config import BREVITY, LANGUAGES, PROFILE_NAMES, THINKING
from core.translations import ENGLISH, KAZAKH
from ui.pages.customize import HOTKEY_TITLES, TABS

DYNAMIC = [
    *(title for title, _ in BREVITY.values()), *(title for title, _ in THINKING.values()),
    *HOTKEY_TITLES.values(), *(title for _, title, _ in TABS), LANGUAGES[""], *PROFILE_NAMES, "Услышано", "Экран", "Буфер", "Вопрос",
    "Собеседник", "Я",
]


def keys() -> list[str]:
    found = dict.fromkeys(DYNAMIC)
    for path in (ROOT / "main.py", *(ROOT / "core").glob("*.py"), *(ROOT / "ui").rglob("*.py")):
        if path.name == "i18n.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("t", "plural"):
                texts = [a.value for a in node.args if isinstance(a, ast.Constant)]
                found.update(dict.fromkeys(x for x in texts if isinstance(x, str) and x))
    return list(found)


def problems() -> list[str]:
    used, result = keys(), []
    for name, table in (("en", ENGLISH), ("kk", KAZAKH)):
        result += [f"{name}: нет перевода {key!r}" for key in used if key not in table]
        result += [f"{name}: лишний {key!r}" for key in table if key not in used]
        for key, text in table.items():
            if sorted(re.findall(r"{[^}]*}", key)) != sorted(re.findall(r"{[^}]*}", text)):
                result.append(f"{name}: другие подстановки {key!r}")
    return result


if __name__ == "__main__":
    found = problems()
    print("\n".join(found) or "Все строки переведены.")
    sys.exit(bool(found))
