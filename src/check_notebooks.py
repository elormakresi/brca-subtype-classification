"""Report notebook code cells that are not valid Python (e.g. Markdown typed into a code cell)."""

import ast
import sys
from pathlib import Path

import nbformat

NOTEBOOKS = Path(__file__).resolve().parents[1] / "notebooks"


def main():
    problems = 0
    for path in sorted(NOTEBOOKS.glob("*.ipynb")):
        nb = nbformat.read(path, as_version=4)
        for i, cell in enumerate(nb.cells, start=1):
            if cell.cell_type != "code":
                continue
            try:
                ast.parse(cell.source)
            except SyntaxError:
                first_line = cell.source.splitlines()[0][:70] if cell.source else ""
                print(f"{path.name}, cell {i}: {first_line!r}")
                problems += 1
    print(f"{problems} invalid code cell(s) found.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
