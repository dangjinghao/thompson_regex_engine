from typing import Callable


class NFATransition:
    input: None | Callable[[str], bool]

    def __init__(self, input: Callable[[str], bool] | str | None, to):
        """ to: NFANode
        """
        if isinstance(input, str):
            self.input = lambda X: X == input
        else:
            self.input = input
        self.to = to

    @staticmethod
    def build_with_any_char(to):
        """
        `.` transition rule
        """
        return NFATransition(lambda X: True, to)
    @staticmethod
    def build_with_group(chars: str, to):
        """
        `[...]` transition rule
        """
        return NFATransition(lambda X: X in chars, to)


class NFANode:
    def __init__(self, transitions: list[NFATransition] | NFATransition | None = None):
        if isinstance(transitions, NFATransition):
            transitions = [transitions]
        self.transitions = transitions

    def add_transition(self, transition: NFATransition):
        if self.transitions is None:
            self.transitions = []
        self.transitions.append(transition)

    def closure(self):
        result = set()
        return closure(self, result)

    def move(self, input: str):
        node_closure = self.closure()
        result: set[NFANode] = set()
        for node in node_closure:
            move(node, input, result)
        return result


class NFA:
    current_states: set[NFANode]
    __start_state: NFANode

    def __init__(self, start_state: NFANode):
        self.__start_state = start_state
        self.current_states = start_state.closure()

    def reset(self):
        self.current_states = self.__start_state.closure()

    def move(self, input: str):
        result: set[NFANode] = set()
        for state in self.current_states:
            result.update(state.move(input))
        self.current_states = result

    def accept(self):
        # get closure for epsilon transitions
        closure_states = set()
        for state in self.current_states:
            closure_states.update(state.closure())
        return accept_state in closure_states


epsilon_input = 'ε'
accept_state = NFANode()


def closure(node: NFANode, result: set[NFANode]):
    if node in result:
        return result
    result.add(node)
    if node == accept_state:
        return result
    for trans in node.transitions:  # type: ignore
        assert trans.input is not None
        if trans.input(epsilon_input):
            closure(trans.to, result)
    return result


def move(node: NFANode, input: str, result: set[NFANode]):
    if node == accept_state:
        return result

    for next_node in node.transitions:  # type: ignore
        assert next_node.input is not None
        if next_node.input(input):
            result.add(next_node.to)
    return result


# 1 -a-> Accept
n1 = NFANode(NFATransition('a', accept_state))
# 2 -ε-> 1
# 2 -ε-> Accept
n2 = NFANode([NFATransition(epsilon_input, n1),
             NFATransition(epsilon_input, accept_state)])
# 3 -b-> 2
n3 = NFANode(NFATransition.build_with_any_char(n2))
# this NFA equivalent to regex expr `.a?`
print(f"{accept_state=}")
print(f"{n1=}")
print(f"{n2=}")
print(f"{n3=}")

nfa = NFA(n3)
print(nfa.current_states)
nfa.move('b')
print(nfa.current_states)
# nfa.move('b')
# print(nfa.current_states)

print(nfa.accept())
