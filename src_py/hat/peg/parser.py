import typing

from hat.peg import common


class Sequence(typing.NamedTuple):
    expressions: typing.List['Expression']


class Choice(typing.NamedTuple):
    expressions: typing.List['Expression']


class Not(typing.NamedTuple):
    expression: 'Expression'


class And(typing.NamedTuple):
    expression: 'Expression'


class OneOrMore(typing.NamedTuple):
    expression: 'Expression'


class ZeroOrMore(typing.NamedTuple):
    expression: 'Expression'


class Optional(typing.NamedTuple):
    expression: 'Expression'


class Identifier(typing.NamedTuple):
    value: str


class Literal(typing.NamedTuple):
    value: str


class Class(typing.NamedTuple):
    values: list[str | tuple[str, str]]


class Dot(typing.NamedTuple):
    pass


Expression: typing.TypeAlias = (Sequence | Choice | Not | And | OneOrMore |
                                ZeroOrMore | Optional | Identifier | Literal |
                                Class | Dot)


class Parser:

    def __init__(self,
                 definitions: dict[str, Expression],
                 starting: str):
        self._definitions = definitions
        self._starting = Identifier(starting)

    def parse(self,
              data: str,
              debug_cb: common.DebugCb | None = None
              ) -> common.Node:
        matcher = _Matcher(definitions=self._definitions,
                           data=data,
                           debug_cb=debug_cb)

        values = matcher.match(self._starting)
        if values is None:
            raise Exception("could not match starting definition")

        return values[0]


class _Matcher:

    def __init__(self,
                 definitions: dict[str, Expression],
                 data: str,
                 debug_cb: common.DebugCb | None):
        self._definitions = definitions
        self._data = data
        self._debug_cb = debug_cb
        self._call_stack = []
        self._call_frames = set()
        self._position = 0

    def match(self, expression: Expression) -> list[common.Node | str] | None:
        return _matchers[type(expression)](self, expression)

    def _match_sequence(self, expression):
        position = self._position
        values = []

        for i in expression.expressions:
            i_values = self.match(i)
            if i_values is None:
                self._position = position
                return

            values.extend(i_values)

        return values

    def _match_choice(self, expression):
        for i in expression.expressions:
            values = self.match(i)
            if values is not None:
                return values

    def _match_not(self, expression):
        position = self._position
        values = self.match(expression.expression)
        self._position = position

        return None if values is not None else []

    def _match_and(self, expression):
        position = self._position
        values = self.match(expression.expression)
        self._position = position

        return [] if values is not None else None

    def _match_one_or_more(self, expression):
        return self.match(Sequence([expression.expression,
                                    ZeroOrMore(expression.expression)]))

    def _match_zero_or_more(self, expression):
        values = []
        while True:
            position = self._position

            i_values = self.match(expression.expression)
            if i_values is None:
                return values

            if self._position == position:
                raise Exception('infinite matching loop detected')

            values.extend(i_values)

    def _match_optional(self, expression):
        values = self.match(expression.expression)

        return values if values is not None else []

    def _match_identifier(self, expression):
        name = expression.value

        call_frame = common.CallFrame(name=name,
                                      position=self._position)
        if call_frame in self._call_frames:
            raise Exception('infinite matching recursion detected')

        self._call_stack.append(call_frame)
        self._call_frames.add(call_frame)

        values = self.match(self._definitions[name])
        node = common.Node(name, values) if values is not None else None

        if self._debug_cb:
            state = common.DebugState(data=self._data,
                                      position=self._position,
                                      node=node,
                                      call_stack=self._call_stack)
            self._debug_cb(state)

        self._call_stack.pop()
        self._call_frames.remove(call_frame)

        return [node] if node is not None else None

    def _match_literal(self, expression):
        if not self._data.startswith(expression.value, self._position):
            return

        self._position += len(expression.value)
        return [expression.value]

    def _match_class(self, expression):
        if self._position >= len(self._data):
            return

        char = self._data[self._position]

        for i in expression.values:
            if isinstance(i, str):
                matched = char == i

            else:
                matched = i[0] <= char <= i[1]

            if matched:
                self._position += 1
                return [char]

    def _match_dot(self, expression):
        if self._position >= len(self._data):
            return

        char = self._data[self._position]

        self._position += 1
        return [char]


_matchers = {Sequence: _Matcher._match_sequence,
             Choice: _Matcher._match_choice,
             Not: _Matcher._match_not,
             And: _Matcher._match_and,
             OneOrMore: _Matcher._match_one_or_more,
             ZeroOrMore: _Matcher._match_zero_or_more,
             Optional: _Matcher._match_optional,
             Identifier: _Matcher._match_identifier,
             Literal: _Matcher._match_literal,
             Class: _Matcher._match_class,
             Dot: _Matcher._match_dot}
