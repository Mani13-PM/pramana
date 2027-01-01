"""Unit tests for tools/parse_gazette.py, on a one-page Act with made-up words. Needs no download.

    python3 -m unittest discover -s tests
"""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_X, CENTRE_X = 120, 250     # where the Gazette sets running text and centred headings


def parse(*lines):
    """Parse a page of (x, text) lines under a Chapter I heading. Returns its sections."""
    rows = [(CENTRE_X, "CHAPTER I"), (CENTRE_X, "PRELIMINARY"), *lines]
    page = "\n".join(
        f'<line xMin="{x}" yMin="{y}" xMax="470" yMax="{y + 9}">'
        f'<word xMin="{x}" yMin="{y}" xMax="470" yMax="{y + 9}">{text}</word></line>'
        for y, (x, text) in zip(range(100, 790, 12), rows))
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d, "act.bbox.html"), Path(d, "act.json")
        src.write_text(f'<page width="595" height="842">{page}</page>', encoding="utf-8")
        subprocess.run([sys.executable, ROOT / "tools/parse_gazette.py", src, out, "--id", "act", "--title", "Act",
                        "--no", "1 of 2023", "--gazette", "X"], check=True, stdout=subprocess.DEVNULL)
        return json.loads(out.read_text(encoding="utf-8"))["sections"]


class GroupHeadings(unittest.TestCase):
    def test_heading_belongs_to_the_section_below(self):
        for heading in ("Of theft", "Of causing miscarriage, etc.", "B.—Warrant of arrest"):
            with self.subTest(heading):
                first, second = parse((TEXT_X, "1. First section."), (CENTRE_X, heading), (TEXT_X, "2. Second section."))
                self.assertEqual((first["text"], first["group"]), ("First section.", None))
                self.assertEqual((second["text"], second["group"]), ("Second section.", heading))

    def test_text_that_only_looks_like_a_heading(self):
        for line in ((CENTRE_X, "Of theft he is guilty."), (TEXT_X, "Of theft")):
            with self.subTest(line):
                self.assertEqual(parse((TEXT_X, "1. First section."), line)[0]["text"], f"First section. {line[1]}")

    def test_small_letters_count_only_before_the_first_section(self):
        line = (CENTRE_X, "of abetment")
        self.assertEqual(parse(line, (TEXT_X, "1. First section."))[0]["group"], "of abetment")
        self.assertEqual(parse((TEXT_X, "1. The offence"), line)[0]["text"], "The offence of abetment")


if __name__ == "__main__":
    unittest.main()
