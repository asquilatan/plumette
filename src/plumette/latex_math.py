"""Offline LaTeX math to Typst math transpiler for Plumette.

Translates standard LaTeX math syntax (fractions, roots, sums/integrals/limits,
Greek letters, relations, arrows, matrices, cases, accents, font commands,
scripts) into native Typst math expressions with zero network dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Direct 0-argument LaTeX command -> Typst math symbol/operator
_SYMBOLS: dict[str, str] = {
    # Greek lowercase
    "alpha": "alpha",
    "beta": "beta",
    "gamma": "gamma",
    "delta": "delta",
    "epsilon": "epsilon.alt",
    "varepsilon": "epsilon",
    "zeta": "zeta",
    "eta": "eta",
    "theta": "theta",
    "vartheta": "theta.alt",
    "iota": "iota",
    "kappa": "kappa",
    "lambda": "lambda",
    "mu": "mu",
    "nu": "nu",
    "xi": "xi",
    "pi": "pi",
    "varpi": "pi.alt",
    "rho": "rho",
    "varrho": "rho.alt",
    "sigma": "sigma",
    "varsigma": "sigma.alt",
    "tau": "tau",
    "upsilon": "upsilon",
    "phi": "phi.alt",
    "varphi": "phi",
    "chi": "chi",
    "psi": "psi",
    "omega": "omega",
    # Greek uppercase
    "Gamma": "Gamma",
    "Delta": "Delta",
    "Theta": "Theta",
    "Lambda": "Lambda",
    "Xi": "Xi",
    "Pi": "Pi",
    "Sigma": "Sigma",
    "Upsilon": "Upsilon",
    "Phi": "Phi",
    "Psi": "Psi",
    "Omega": "Omega",
    # Big operators & named functions
    "sum": "sum",
    "prod": "product",
    "coprod": "product.co",
    "int": "integral",
    "iint": "integral.double",
    "iiint": "integral.triple",
    "oint": "integral.cont",
    "bigcup": "union.big",
    "bigcap": "sect.big",
    "bigoplus": "plus.circle.big",
    "bigotimes": "times.circle.big",
    "lim": "lim",
    "limsup": "limsup",
    "liminf": "liminf",
    "sup": "sup",
    "inf": "inf",
    "max": "max",
    "min": "min",
    "arg": "arg",
    "argmax": 'op("arg max", limits: #true)',
    "argmin": 'op("arg min", limits: #true)',
    "det": "det",
    "dim": "dim",
    "gcd": "gcd",
    "ker": "ker",
    "deg": "deg",
    "exp": "exp",
    "log": "log",
    "ln": "ln",
    "lg": "lg",
    "sin": "sin",
    "cos": "cos",
    "tan": "tan",
    "cot": "cot",
    "sec": "sec",
    "csc": "csc",
    "arcsin": "arcsin",
    "arccos": "arccos",
    "arctan": "arctan",
    "sinh": "sinh",
    "cosh": "cosh",
    "tanh": "tanh",
    "mod": "mod",
    "Pr": "Pr",
    # Relations
    "le": "<=",
    "leq": "<=",
    "leqslant": "<=",
    "ge": ">=",
    "geq": ">=",
    "geqslant": ">=",
    "ne": "!=",
    "neq": "!=",
    "approx": "approx",
    "equiv": "equiv",
    "sim": "tilde.op",
    "simeq": "tilde.eq",
    "cong": "tilde.equiv",
    "propto": "prop",
    "ll": "<<",
    "gg": ">>",
    "in": "in",
    "notin": "in.not",
    "ni": "in.rev",
    "subset": "subset",
    "subseteq": "subset.eq",
    "supset": "supset",
    "supseteq": "supset.eq",
    "nsubseteq": "subset.eq.not",
    "perp": "perp",
    "parallel": "parallel",
    "mid": "|",
    "models": "models",
    "vdash": "tack.r",
    "dashv": "tack.l",
    # Binary operators & set ops
    "times": "times",
    "cdot": "dot.c",
    "cdots": "dots.c",
    "ldots": "dots.h",
    "dots": "dots.h",
    "vdots": "dots.v",
    "ddots": "dots.down",
    "pm": "plus.minus",
    "mp": "minus.plus",
    "div": "div",
    "ast": "ast.op",
    "star": "star.op",
    "circ": "compose",
    "bullet": "bullet",
    "oplus": "plus.circle",
    "ominus": "minus.circle",
    "otimes": "times.circle",
    "odot": "dot.circle",
    "cup": "union",
    "cap": "sect",
    "setminus": "without",
    "land": "and",
    "wedge": "and",
    "lor": "or",
    "vee": "or",
    "neg": "not",
    "lnot": "not",
    # Arrows
    "to": "->",
    "rightarrow": "->",
    "leftarrow": "<-",
    "gets": "<-",
    "leftrightarrow": "<->",
    "longrightarrow": "-->",
    "longleftarrow": "<--",
    "longleftrightarrow": "<-->",
    "Rightarrow": "=>",
    "implies": "==>",
    "Leftarrow": "<=",
    "Leftrightarrow": "<=>",
    "iff": "<==>",
    "mapsto": "|->",
    "uparrow": "arrow.t",
    "downarrow": "arrow.b",
    "updownarrow": "arrow.t.b",
    # Misc symbols
    "infty": "infinity",
    "partial": "diff",
    "nabla": "nabla",
    "forall": "forall",
    "exists": "exists",
    "nexists": "exists.not",
    "emptyset": "emptyset",
    "varnothing": "emptyset",
    "ell": "ell",
    "hbar": "planck.reduce",
    "Re": "Re",
    "Im": "Im",
    "aleph": "aleph",
    "angle": "angle",
    "triangle": "triangle.t",
    "square": "square",
    "checkmark": "checkmark",
    "prime": "prime",
    # Delimiters
    "langle": "chevron.l",
    "rangle": "chevron.r",
    "lfloor": "floor.l",
    "rfloor": "floor.r",
    "lceil": "ceil.l",
    "rceil": "ceil.r",
    "lvert": "|",
    "rvert": "|",
    "lVert": "||",
    "rVert": "||",
    "Vert": "||",
    "vert": "|",
    # Spacing
    "quad": "quad",
    "qquad": "wide",
    ",": "thin",
    ";": "med",
    ":": "med",
    "!": "",
    " ": "space",
    "displaystyle": "",
    "textstyle": "",
    "limits": "",
    "nolimits": "",
    "big": "",
    "Big": "",
    "bigg": "",
    "Bigg": "",
    "bigl": "",
    "bigr": "",
    "Bigl": "",
    "Bigr": "",
}

_UNARY_WRAPPERS: dict[str, str] = {
    "hat": "hat",
    "widehat": "hat",
    "bar": "macron",
    "overline": "overline",
    "underline": "underline",
    "vec": "arrow",
    "tilde": "tilde",
    "widetilde": "tilde",
    "dot": "dot",
    "ddot": "dot.double",
    "mathrm": "upright",
    "mathbf": "bold",
    "boldsymbol": "bold",
    "bm": "bold",
    "mathit": "italic",
    "mathsf": "sans",
    "mathtt": "mono",
    "mathbb": "bb",
    "mathcal": "cal",
    "mathfrak": "frak",
    "overbrace": "overbrace",
    "underbrace": "underbrace",
    "cancel": "cancel",
    "boxed": "rect",
}

_TEXT_COMMANDS: frozenset[str] = frozenset(
    {"text", "textrm", "textbf", "textit", "texttt", "mbox"}
)

_MATRIX_DELIMS: dict[str, str] = {
    "matrix": "#none",
    "pmatrix": '"("',
    "bmatrix": '"["',
    "Bmatrix": '"{"',
    "vmatrix": '"|"',
    "Vmatrix": '"||"',
    "smallmatrix": "#none",
}

_TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+)
    | (?P<cmd>\\(?:[a-zA-Z]+|[^a-zA-Z\s]))
    | (?P<num>\d+(?:\.\d+)?)
    | (?P<alpha>[a-zA-Z]+)
    | (?P<sym>[{}\[\]()^_&'.,:;!+\-=<>/*|~])
    | (?P<other>.)
    """,
    re.VERBOSE,
)


@dataclass(frozen=True)
class _Tok:
    kind: str
    value: str


def _tokenize(src: str) -> list[_Tok]:
    tokens: list[_Tok] = []
    for m in _TOKEN_RE.finditer(src):
        kind = m.lastgroup
        assert kind is not None
        val = m.group()
        if kind == "ws":
            continue
        tokens.append(_Tok(kind, val))
    return tokens


def _escape_typst_string(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _extract_raw_braced(src: str, pos: int) -> tuple[str, int]:
    """Extract raw text inside `{...}` starting at `pos` (pointing to `{`)."""
    if pos >= len(src) or src[pos] != "{":
        return "", pos
    depth = 1
    i = pos + 1
    while i < len(src) and depth > 0:
        if src[i] == "\\" and i + 1 < len(src):
            i += 2
            continue
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[pos + 1 : i], i + 1
        i += 1
    return src[pos + 1 :], len(src)


class _Parser:
    def __init__(self, tokens: list[_Tok]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> _Tok | None:
        idx = self.pos + offset
        return self.tokens[idx] if 0 <= idx < len(self.tokens) else None

    def next(self) -> _Tok:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse_until(self, stop: set[str] | None = None) -> str:
        parts: list[str] = []
        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if stop and tok.value in stop:
                break
            if tok.kind == "cmd" and tok.value == r"\end":
                break
            if tok.kind == "cmd" and tok.value == r"\right":
                break
            part = self._parse_scripted_atom()
            if part:
                parts.append(part)
        return " ".join(parts)

    def _parse_scripted_atom(self) -> str:
        base = self._parse_atom()
        if not base:
            return ""
        sub: str | None = None
        sup: str | None = None
        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.value == "_":
                self.next()
                sub = self._parse_arg_grouped()
            elif tok.value == "^":
                self.next()
                sup = self._parse_arg_grouped()
            elif tok.value == "'":
                self.next()
                base = f"{base}'"
            else:
                break
        if sub is not None:
            base = f"{base}_({sub})"
        if sup is not None:
            base = f"{base}^({sup})"
        return base

    def _parse_arg_grouped(self) -> str:
        tok = self.peek()
        if tok is None:
            return ""
        if tok.value == "{":
            self.next()
            inner = self.parse_until({"}"})
            if self.peek() and self.peek().value == "}":
                self.next()
            return inner
        return self._parse_atom()

    def _parse_optional_bracket(self) -> str | None:
        tok = self.peek()
        if tok and tok.value == "[":
            self.next()
            inner = self.parse_until({"]"})
            if self.peek() and self.peek().value == "]":
                self.next()
            return inner
        return None

    def _parse_atom(self) -> str:
        tok = self.next()
        if tok.kind == "num":
            return tok.value

        if tok.kind == "alpha":
            # In LaTeX math, adjacent letters like `mc` mean `m c`.
            if len(tok.value) == 1:
                return tok.value
            return " ".join(tok.value)

        if tok.value == "{":
            inner = self.parse_until({"}"})
            if self.peek() and self.peek().value == "}":
                self.next()
            return f"({inner})" if inner else ""

        if tok.value == "}":
            return ""

        if tok.kind == "cmd":
            return self._parse_command(tok.value[1:])

        if tok.value == "~":
            return "space"

        if tok.value == "&":
            return "&"

        return tok.value

    def _parse_delim_token(self) -> str:
        tok = self.peek()
        if tok is None:
            return ""
        self.next()
        if tok.value == ".":
            return ""
        if tok.kind == "cmd":
            name = tok.value[1:]
            if name in {"{", "}"}:
                return name
            return _SYMBOLS.get(name, name)
        return tok.value

    def _parse_command(self, name: str) -> str:
        # Escaped literal punctuation
        if name in {"{", "}", "%", "#", "$", "&", "_"}:
            return f'"{name}"' if name in {"%", "#", "$", "&", "_"} else f"\\{name}"
        if name == "\\":
            return "\\"

        # Fractions & binomials
        if name in {"frac", "dfrac", "tfrac", "cfrac"}:
            num = self._parse_arg_grouped()
            den = self._parse_arg_grouped()
            return f"({num})/({den})"
        if name in {"binom", "dbinom", "tbinom"}:
            n_arg = self._parse_arg_grouped()
            k_arg = self._parse_arg_grouped()
            return f"binom({n_arg}, {k_arg})"

        # Square/nth root
        if name == "sqrt":
            opt = self._parse_optional_bracket()
            body = self._parse_arg_grouped()
            if opt:
                return f"root({opt}, {body})"
            return f"sqrt({body})"

        # Text-like commands & operatorname
        if name in _TEXT_COMMANDS:
            raw = self._collect_plain_braced()
            escaped = _escape_typst_string(raw)
            if name == "textbf":
                return f'bold("{escaped}")'
            if name == "textit":
                return f'italic("{escaped}")'
            if name == "texttt":
                return f'mono("{escaped}")'
            return f'"{escaped}"'

        if name == "operatorname":
            raw = self._collect_plain_braced()
            return f'op("{_escape_typst_string(raw)}")'

        if name == "pmod":
            arg = self._parse_arg_grouped()
            return f"(mod {arg})"

        # \left ... \right
        if name == "left":
            left_d = self._parse_delim_token()
            inner = self.parse_until(None)
            right_d = ""
            if self.peek() and self.peek().value == r"\right":
                self.next()
                right_d = self._parse_delim_token()
            if left_d and right_d:
                return f"lr({left_d} {inner} {right_d})"
            return f"{left_d} {inner} {right_d}".strip()

        # Environments: \begin{...} ... \end{...}
        if name == "begin":
            env = self._collect_plain_braced().strip()
            return self._parse_environment(env)

        # Unary formatting/accent wrappers
        if name in _UNARY_WRAPPERS:
            fn = _UNARY_WRAPPERS[name]
            arg = self._parse_arg_grouped()
            return f"{fn}({arg})"

        # Known 0-arg symbols
        if name in _SYMBOLS:
            return _SYMBOLS[name]

        # Fallback: emit unknown command as upright operator text so Typst never fails
        return f'op("{_escape_typst_string(name)}")'

    def _collect_plain_braced(self) -> str:
        """Collect tokens inside `{...}` as plain readable text (for \\text{...} / env names)."""
        tok = self.peek()
        if tok is None:
            return ""
        if tok.value != "{":
            t = self.next()
            return t.value.lstrip("\\")
        self.next()  # consume '{'
        depth = 1
        parts: list[str] = []
        while self.pos < len(self.tokens) and depth > 0:
            t = self.next()
            if t.value == "{":
                depth += 1
                parts.append("{")
            elif t.value == "}":
                depth -= 1
                if depth > 0:
                    parts.append("}")
            elif t.kind == "cmd":
                parts.append(t.value[1:])
            else:
                parts.append(t.value)
        return " ".join(parts) if len(parts) > 1 and all(p.isalnum() for p in parts) else "".join(parts)

    def _parse_environment(self, env: str) -> str:
        rows: list[list[str]] = [[]]
        current_cell: list[str] = []

        while self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            if tok.kind == "cmd" and tok.value == r"\end":
                self.next()
                self._collect_plain_braced()
                break
            if tok.kind == "cmd" and tok.value == r"\\":
                self.next()
                rows[-1].append(" ".join(current_cell).strip())
                current_cell = []
                rows.append([])
                continue
            if tok.value == "&":
                self.next()
                rows[-1].append(" ".join(current_cell).strip())
                current_cell = []
                continue
            part = self._parse_scripted_atom()
            if part:
                current_cell.append(part)

        if current_cell or not rows[-1]:
            rows[-1].append(" ".join(current_cell).strip())
        # Drop trailing empty row caused by trailing `\\`
        if len(rows) > 1 and all(c == "" for c in rows[-1]):
            rows.pop()

        if env in _MATRIX_DELIMS:
            delim = _MATRIX_DELIMS[env]
            row_strs = [", ".join(r) for r in rows]
            return f"mat(delim: {delim}, " + "; ".join(row_strs) + ")"

        if env == "cases":
            case_rows = [" & ".join(r) for r in rows]
            return "cases(" + ", ".join(case_rows) + ")"

        # aligned / align / align* / gather / split
        line_strs = [" & ".join(r) for r in rows]
        return r" \ ".join(line_strs)


_TEXT_CMD_RE = re.compile(
    r"\\(text|textrm|textbf|textit|texttt|mbox|operatorname)\{"
)


def _letters_id(n: int) -> str:
    """Encode a non-negative integer using only ASCII uppercase letters (valid LaTeX cmd)."""
    chars: list[str] = []
    while True:
        chars.append(chr(ord("A") + (n % 26)))
        n //= 26
        if n == 0:
            break
    return "".join(reversed(chars))


def _preprocess_text_commands(src: str) -> tuple[str, dict[str, str]]:
    """Preserve exact spaces inside \\text{...} before whitespace-stripping tokenization."""
    placeholders: dict[str, str] = {}
    out: list[str] = []
    i = 0
    counter = 0
    while i < len(src):
        m = _TEXT_CMD_RE.search(src, i)
        if not m:
            out.append(src[i:])
            break
        out.append(src[i : m.start()])
        cmd = m.group(1)
        brace_start = m.end() - 1
        raw_content, end_pos = _extract_raw_braced(src, brace_start)
        key = f"PLUMETTETEXT{_letters_id(counter)}END"
        counter += 1
        escaped = _escape_typst_string(raw_content)
        if cmd == "textbf":
            placeholders[key] = f'bold("{escaped}")'
        elif cmd == "textit":
            placeholders[key] = f'italic("{escaped}")'
        elif cmd == "texttt":
            placeholders[key] = f'mono("{escaped}")'
        elif cmd == "operatorname":
            placeholders[key] = f'op("{escaped}")'
        else:
            placeholders[key] = f'"{escaped}"'
        out.append(f" \\{key} ")
        i = end_pos
    return "".join(out), placeholders


def latex_to_typst(latex: str) -> str:
    """Convert a LaTeX math expression string to a Typst math expression string."""
    cleaned = latex.strip()
    if cleaned.startswith("$$") and cleaned.endswith("$$") and len(cleaned) >= 4:
        cleaned = cleaned[2:-2].strip()
    elif cleaned.startswith("$") and cleaned.endswith("$") and len(cleaned) >= 2:
        cleaned = cleaned[1:-1].strip()
    if not cleaned:
        return ""

    preprocessed, placeholders = _preprocess_text_commands(cleaned)
    tokens = _tokenize(preprocessed)
    # Inject placeholders cleanly into _Parser by replacing placeholder commands
    parser = _Parser(tokens)
    result = parser.parse_until(None)
    for key, replacement in placeholders.items():
        result = result.replace(f'op("{key}")', replacement)
    return result.strip()
