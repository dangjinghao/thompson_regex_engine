from typing import Callable


ε_input = ""


class NFATransition:
    input: None | Callable[[str], bool]

    def __init__(self, input: Callable[[str], bool] | str | None, to):
        """ to: NFAState
        """
        if isinstance(input, str):
            assert len(input) <= 1
            self.input = lambda X: X == input
        else:
            self.input = input
        self.to = to

    @staticmethod
    def build_with_any_char(to):
        """
        `.` transition rule
        """
        return NFATransition(lambda X: X != ε_input and X != '\n', to)

    @staticmethod
    def build_with_group(chars: str, to):
        """
        `[...]` transition rule
        """
        return NFATransition(lambda X, _chars=chars: X != ε_input and X in _chars, to)


class NFAState:
    def __init__(self, transitions: list[NFATransition] | NFATransition | None = None):
        if isinstance(transitions, NFATransition):
            transitions = [transitions]
        self.transitions = transitions

    def add_transition(self, transition: NFATransition):
        if self.transitions is None:
            self.transitions = []
        self.transitions.append(transition)

    @staticmethod
    def __closure(state, result):
        if state in result:
            return result
        result.add(state)
        if state.is_accept():
            return result
        for trans in state.transitions:  # type: ignore
            assert trans.input is not None
            if trans.input(ε_input):
                NFAState.__closure(trans.to, result)
        return result

    def closure(self):
        result = set()
        return NFAState.__closure(self, result)

    @staticmethod
    def __move(state, input: str, result):
        if state.is_accept():
            # skip accept state
            return result

        for next_state in state.transitions:
            assert next_state.input
            if next_state.input(input):
                result.add(next_state.to)
        return result

    def move(self, input: str):
        state_closure = self.closure()
        result: set[NFAState] = set()
        for state in state_closure:
            NFAState.__move(state, input, result)
        return result

    def is_accept(self):
        return self.transitions is None


class NFA:
    current_states: set[NFAState]
    start_state: NFAState
    end_state: NFAState

    def __init__(self, start_state: NFAState, end_state: NFAState):
        self.start_state = start_state
        self.end_state = end_state
        self.current_states = start_state.closure()

    def reset(self):
        self.current_states = self.start_state.closure()
        return self

    def move(self, input: str):
        result: set[NFAState] = set()
        for state in self.current_states:
            result.update(state.move(input))
        self.current_states = result
        return self

    def is_accept(self):
        # get closure for epsilon transitions
        closure_states = set()
        for state in self.current_states:
            closure_states.update(state.closure())
        return any(_s.is_accept() for _s in closure_states)

    def match(self, full_input: str):
        for input in full_input:
            self.move(input)
        return self

    @staticmethod
    def union(nfa1, nfa2):
        """ basic regular language operation 1/3 - union: nfa1 | nfa2
        """
        assert isinstance(nfa1, NFA)
        assert isinstance(nfa2, NFA)
        new_start = NFAState([NFATransition(ε_input, nfa1.start_state),
                              NFATransition(ε_input, nfa2.start_state)])
        # modify nfa1 and nfa2's end state
        new_end = NFAState()
        assert nfa1.end_state.is_accept()
        assert nfa2.end_state.is_accept()
        nfa1.end_state.add_transition(NFATransition(ε_input, new_end))
        nfa2.end_state.add_transition(NFATransition(ε_input, new_end))
        new_nfa = NFA(new_start, new_end)
        return new_nfa

    def __or__(self, other):
        return NFA.union(self, other)

    def __add__(self, other):
        return NFA.concat(self, other)

    @staticmethod
    def concat(nfa1, nfa2):
        """ basic regular language operation 2/3 - concat: nfa1 nfa2
        """
        assert isinstance(nfa1, NFA)
        assert isinstance(nfa2, NFA)
        assert nfa1.end_state.is_accept()
        assert nfa2.end_state.is_accept()
        nfa1.end_state.add_transition(
            NFATransition(ε_input, nfa2.start_state))
        return NFA(nfa1.start_state, nfa2.end_state)

    @staticmethod
    def star(nfa):
        """ basic regular language operation 3/3 - star: nfa*
        """
        assert isinstance(nfa, NFA)
        assert nfa.end_state.is_accept()
        ε_nfa = NFA.build_ε_nfa()
        new_start = ε_nfa.start_state
        new_end = ε_nfa.end_state
        new_start.add_transition(NFATransition(ε_input, nfa.start_state))
        nfa.end_state.add_transition(NFATransition(ε_input, new_end))
        nfa.end_state.add_transition(NFATransition(ε_input, new_start))
        return NFA(new_start, new_end)

    @staticmethod
    def build_ε_nfa():
        start = NFAState()
        end = NFAState()
        start.add_transition(NFATransition(ε_input, end))
        return NFA(start, end)

