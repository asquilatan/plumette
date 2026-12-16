"""Unit tests for Plumette's recursive rich-text inline parser."""

from plumette.richtext import CodeNode, MathNode, StyledNode, TextNode, parse_inline, strip_inline


def test_plain_text_and_empty() -> None:
    assert parse_inline("") == ()
    assert parse_inline("Hello world") == (TextNode("Hello world"),)
    assert strip_inline("Hello world") == "Hello world"


def test_basic_formatting_tokens() -> None:
    nodes = parse_inline("**bold** *italic* __under__ ==mark== `code` $x^2$")
    kinds = [type(n).__name__ for n in nodes]
    assert "StyledNode" in kinds
    assert CodeNode("code") in nodes
    assert MathNode("x^2") in nodes
    assert strip_inline("**bold** *italic* __under__ ==mark== `code` $x^2$") == (
        "bold italic under mark code x^2"
    )


def test_highlight_does_not_force_bold() -> None:
    nodes = parse_inline("==highlighted==")
    assert nodes == (StyledNode("highlight", (TextNode("highlighted"),)),)


def test_nested_formatting_combinations() -> None:
    nodes = parse_inline("**bold and *italic* and __under__**")
    assert nodes == (
        StyledNode(
            "bold",
            (
                TextNode("bold and "),
                StyledNode("italic", (TextNode("italic"),)),
                TextNode(" and "),
                StyledNode("underline", (TextNode("under"),)),
            ),
        ),
    )

    triple = parse_inline("***bold italic***")
    assert triple == (
        StyledNode("bold", (StyledNode("italic", (TextNode("bold italic"),)),)),
    )

    trailing_triple = parse_inline("**bold and *italic***")
    assert trailing_triple == (
        StyledNode(
            "bold",
            (
                TextNode("bold and "),
                StyledNode("italic", (TextNode("italic"),)),
            ),
        ),
    )


def test_colored_spans_and_nested_inner() -> None:
    nodes = parse_inline("[**important** note](color:#C00000)")
    assert nodes == (
        StyledNode(
            "color",
            (StyledNode("bold", (TextNode("important"),)), TextNode(" note")),
            value="#C00000",
        ),
    )
    assert strip_inline("[**important** note](color:red)") == "important note"


def test_escapes_and_unmatched_delimiters() -> None:
    assert strip_inline(r"Price is \$5 and 2 \* 3 = 6") == "Price is $5 and 2 * 3 = 6"
    assert parse_inline("a * b + c") == (TextNode("a * b + c"),)
    assert parse_inline("Cost is $5 today") == (TextNode("Cost is $5 today"),)
    # Code and math stay literal inside delimiters
    assert parse_inline("`**not bold**`") == (CodeNode("**not bold**"),)
    assert parse_inline(r"$a_1 + b_2$") == (MathNode("a_1 + b_2"),)
