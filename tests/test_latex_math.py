"""Unit tests for Pluma's offline LaTeX-to-Typst math transpiler."""

import pytest
import typst

from pluma.latex_math import latex_to_typst


@pytest.mark.parametrize(
    "latex,expected_substrings",
    [
        (r"E = mc^2", ["m c^(2)"]),
        (r"O(n \log n)", ["log", "n"]),
        (r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", ["plus.minus", "sqrt(", "/("]),
        (r"\sqrt[3]{x + 1}", ["root(3,"]),
        (r"\sum_{i=1}^{n} x_i^2", ["sum_(i = 1)^(n)", "x_(i)^(2)"]),
        (r"\int_0^\infty e^{-t} dt", ["integral_(0)^(infinity)", "d t"]),
        (r"\text{Throughput} = \frac{N}{T_{\text{commit}}}", ['"Throughput"', '"commit"']),
        (r"\alpha + \beta \le \gamma \neq \Omega", ["alpha", "beta", "<=", "gamma", "!=", "Omega"]),
        (r"\mathbf{A} \in \mathbb{R}^{m \times n}", ["bold(A)", "in", "bb(R)", "times"]),
        (r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}", ['mat(delim: "["', "1, 2; 3, 4"]),
        (r"\begin{cases} x^2 & x \ge 0 \\ -x & x < 0 \end{cases}", ["cases(", ">="]),
        (r"\left( \frac{x}{y} \right)", ["lr((", "))"]),
        (r"\hat{y} = \bar{x} + \vec{v}", ["hat(y)", "macron(x)", "arrow(v)"]),
    ],
)
def test_latex_translations_and_typst_compilation(
    latex: str, expected_substrings: list[str]
) -> None:
    converted = latex_to_typst(latex)
    for sub in expected_substrings:
        assert sub in converted, f"Expected {sub!r} in {converted!r}"

    # Every translated expression must compile cleanly in Typst
    pdf = typst.compile(f"$ {converted} $".encode("utf-8"), format="pdf")
    assert isinstance(pdf, bytes) and pdf.startswith(b"%PDF")


def test_strips_outer_dollar_delimiters() -> None:
    assert latex_to_typst(r"$x^2$") == "x^(2)"
    assert latex_to_typst(r"$$x^2$$") == "x^(2)"
    assert latex_to_typst("") == ""
