from collections.abc import Callable, Sequence
import typing


class Node(typing.NamedTuple):
    """Abstract syntax tree node.

    Node names are identifiers of parser's definitions and values
    are other nodes or string values representing matched `Literal`, `Class`
    or `Dot` leaves.

    """
    name: str
    value: Sequence[typing.Union['Node', str]]


Action: typing.TypeAlias = Callable[[Node, Sequence], typing.Any]
"""Action"""


class CallFrame(typing.NamedTuple):
    """Call frame"""
    name: str
    position: int


class DebugState(typing.NamedTuple):
    """Debug state"""
    data: str
    """input data"""
    position: int
    """current input data position"""
    node: Node | None
    """matched node or ``None`` if match failed"""
    call_stack: Sequence[CallFrame]
    """call stack"""


DebugCb: typing.TypeAlias = Callable[[DebugState], None]
"""Debug callback"""


def walk_ast(node: Node,
             actions: dict[str, Action],
             default_action: Action | None = None
             ) -> typing.Any:
    """Simple depth-first abstract syntax tree walker.

    Actions are key value pairs where keys represent node names and values
    are callables that should be called for appropriate node. Each callable
    receives matched node and list of results from recursively applying
    this function on child nodes. For nodes which name doesn't match any
    action, default action is used. If default action is not defined and node
    name doesn't match action, result is None and recursion is stopped.

    """
    action = actions.get(node.name, default_action)
    if not action:
        return

    children = [walk_ast(i, actions, default_action)
                if isinstance(i, Node) else i
                for i in node.value]

    return action(node, children)


def console_debug_cb(state: DebugState):
    """Simple console debugger."""
    success = '+++' if state.node else '---'
    stack = ', '.join(frame.name for frame in reversed(state.call_stack))
    position = state.call_stack[-1].position

    print(success, stack)
    print('<<<', state.data[position:state.position])
    print('>>>', state.data[state.position:], flush=True)
