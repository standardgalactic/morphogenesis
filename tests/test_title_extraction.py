import unittest
from morphogenesis.corpus.extraction import plain_tex_title, latex_metadata


class TestTitleExtraction(unittest.TestCase):
    def test_decorated_textbook(self):
        title = (r"\vspace{-1cm} {\color{NavyBlue}\rule{\linewidth}{1.5pt}} "
                 r"[0.6em] \Huge Calculus as the Geometry of [0.3em] "
                 r"Relationship and Controlled Change [0.4em] "
                 r"{\large A Structural Textbook on Differential and Integral Theory} "
                 r"[0.3em] {\color{NavyBlue}\rule{\linewidth}{1.5pt}}")
        expected = ("Calculus as the Geometry of Relationship and Controlled Change "
                    "A Structural Textbook on Differential and Integral Theory")
        self.assertEqual(plain_tex_title(title), expected)
        self.assertEqual(latex_metadata(r"\title{"+title+"}")["title"], expected)

    def test_linebreaks_and_wrappers(self):
        self.assertEqual(plain_tex_title(
            r"\Huge A \\[0.5em] \textcolor{NavyBlue}{\textbf{Nested \emph{Title}}} \& More"),
            "A Nested Title & More")

    def test_preserve_unknown_math(self):
        self.assertEqual(plain_tex_title(r"\Large On \frac{a}{b} and \alpha"),
                         r"On \frac{a}{b} and \alpha")
        self.assertEqual(plain_tex_title("A [2026] Study"), "A [2026] Study")

    def test_pdf_alternative(self):
        self.assertEqual(plain_tex_title(r"\texorpdfstring{$\alpha$}{Alpha}"),
                         "Alpha")


if __name__ == "__main__":
    unittest.main()
