import functools

import pytest

from hat import peg


def test_example():
    grammar = peg.Grammar(r'''
        Expr    <- Sum
        Sum     <- Product (('+' / '-') Product)*
        Product <- Value (('*' / '/') Value)*
        Value   <- Spacing ([0-9]+ / '(' Expr ')') Spacing
        Spacing <- ' '*
    ''', 'Expr')
    ast = grammar.parse('1 + 2 * 3 + (4 - 5) * 6 + 7')
    result = peg.walk_ast(ast, {
        'Expr': lambda n, c: c[0],
        'Sum': lambda n, c: functools.reduce(
            (lambda acc, x: acc + x[1] if x[0] == '+' else acc - x[1]),
            zip(c[1::2], c[2::2]),
            c[0]),
        'Product': lambda n, c: functools.reduce(
            (lambda acc, x: acc * x[1] if x[0] == '*' else acc / x[1]),
            zip(c[1::2], c[2::2]),
            c[0]),
        'Value': lambda n, c: (c[2] if c[1] == '(' else
                               int(''.join(c[1:-1])))})
    assert result == 8


@pytest.mark.parametrize("grammar, starting", [
    ("x -> 'x'", None),
    ("", None),
    ("X <- 'x", None),
    ("X <- [x", None),
    ("X <- ('x'", None),
    (r"X <- '\d'", None),
    ("X <- 'x'\nX <- 'y'", None),
    ("X <- Y", None),
    ("X <- 'x' / ('y' !Y)*", None),
    ("X <- 'x'", 'Y')
])
def test_invalid_grammar(grammar, starting):
    with pytest.raises(Exception):
        peg.Grammar(grammar, starting)


def test_simple_grammar():
    grammar = peg.Grammar("X <- 'x'", 'X')

    node = grammar.parse('x')
    assert node == peg.Node('X', ['x'])

    with pytest.raises(Exception):
        grammar.parse('y')


def test_infinite_recursion_detection():
    grammar = peg.Grammar('x <- x', 'x')
    with pytest.raises(Exception):
        grammar.parse("")


def test_infinite_loop_detection():
    grammar = peg.Grammar("X <- ''*", 'X')
    with pytest.raises(Exception):
        grammar.parse('xyz')


def test_and():
    grammar = peg.Grammar("X <- 'x' & 'y'", 'X')
    node = grammar.parse('xy')
    assert node == peg.Node('X', ['x'])


def test_debug_cb():

    def debug_cb(state):
        assert state.node == peg.Node('X', ['x'])
        assert list(state.call_stack) == [peg.CallFrame('X', 0)]

    grammar = peg.Grammar("X <- 'x'", 'X')
    grammar.parse('x', debug_cb)


@pytest.mark.parametrize("escape", [r'\x41', r'\u0041'])
def test_hex_escape(escape):
    grammar = peg.Grammar(f"X <- '{escape}'", 'X')
    assert grammar.parse('A') == peg.Node('X', ['A'])
