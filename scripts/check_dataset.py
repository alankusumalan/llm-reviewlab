"""Validate the built-in synthetic practice cases and illustrative key."""
from pathlib import Path
from reviewlab.core import load_builtin_cases, load_practice_key


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    cases = load_builtin_cases(root)
    key = load_practice_key(root, cases)
    print(f"Validated {len(cases)} synthetic practice cases and {len(key)} example key entries.")


if __name__ == "__main__":
    main()
