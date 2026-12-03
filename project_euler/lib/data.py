"""Reading the data files some problems come with."""

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def get_data(name: str) -> str:
    """The contents of ``project_euler/data/<name>``.

    Use Project Euler's own filename (e.g. ``0067_triangle.txt``), passed as a
    string literal: the website's build finds these calls to show a preview of the
    file and link to it beside the solution.
    """
    return (DATA_DIR / name).read_text()
