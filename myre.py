from NFA import NFA, NFAState, NFATransition, ε_input
from copy import deepcopy


class Parser:
    def __init__(self, pattern):
        self.pattern = pattern
        self.pos = 0

    def parse_expr(self) -> NFA:
        return self.parse_alt()

    def parse_alt(self) -> NFA:
        nfa = self.parse_factor_concat()
        while self.peek() == "|":
            self.consume("|")
            nfa = nfa | self.parse_factor_concat()
        return nfa

    def parse_factor_concat(self) -> NFA:
        factor_nfa = self.parse_factor()
        while (peek := self.peek()) is not None and peek not in "|)]":
            factor_nfa = factor_nfa + self.parse_factor()
        return factor_nfa

    def parse_factor(self) -> NFA:
        term_nfa = self.parse_term()
        # parse quantifier
        match self.peek():
            case "*":
                term_nfa = NFA.star(term_nfa)
                self.consume("*")
            case "+":
                # <expr> <expr>*
                first: NFA = deepcopy(term_nfa)
                assert isinstance(first, NFA)
                term_nfa = first + NFA.star(term_nfa)
                self.consume("+")
            case "?":
                # ε | <expr>
                ε_nfa = NFA.build_ε_nfa()
                term_nfa = term_nfa | ε_nfa
                self.consume("?")
        return term_nfa

    def parse_term(self) -> NFA:
        match self.peek():
            case ".":
                new_end = NFAState()
                new_start = NFAState(
                    NFATransition.build_with_any_char(new_end))
                self.consume(".")
                return NFA(new_start, new_end)
            case "[":
                return self.parse_char_class()
            case "(":
                return self.parse_sub_expr()
            case _:
                if self.peek() == "\\":
                    _c = self.consume_encoded_char()
                    assert _c
                else:
                    _c = self.consume()
                new_end = NFAState()
                new_start = NFAState(NFATransition(_c, new_end))
                return NFA(new_start, new_end)

    def parse_sub_expr(self) -> NFA:
        self.consume("(")
        nfa = self.parse_expr()
        self.consume(")")
        return nfa

    special_chars = ".*+?|()[]{}^$\\-"

    def consume_encoded_char(self) -> str | None:
        # TODO: hex support
        assert self.consume() == "\\"

        assert (_s := self.consume())
        if _s in Parser.special_chars:
            return _s
        return None

    def parse_char_class(self) -> NFA:
        self.consume("[")
        is_not = False
        if self.peek() == "^":
            is_not = True
            self.consume()
        content = self.parse_char_class_content(is_not)
        self.consume("]")
        return content

    def parse_char_class_content(self, _not=False) -> NFA:
        buf = ""
        nfa = None
        while (seek := self.peek()) is not None and seek not in "|)]":
            match seek:
                case "\\":
                    encoded_char = self.consume_encoded_char()
                    assert encoded_char
                    buf += encoded_char
                case "-":
                    self.consume()
                    assert len(buf) >= 1
                    start = buf[-1]
                    buf = buf[:-1]

                    if len(buf) > 0:
                        # use the buffer chars to create a new NFA
                        end_state = NFAState()
                        if _not:
                            start_state = NFAState(
                                NFATransition(lambda X, _buf=buf: X != ε_input and X not in _buf, end_state))
                        else:
                            start_state = NFAState(
                                NFATransition(lambda X, _buf=buf: X != ε_input and X in _buf, end_state))

                        buf = ""
                        if not nfa:
                            nfa = NFA(start_state, end_state)
                        else:
                            if _not:
                                nfa = nfa + NFA(start_state, end_state)
                            else:
                                nfa = nfa | NFA(start_state, end_state)
                    # create a new NFA with the range
                    end = self.consume()
                    end_state = NFAState()
                    if _not:
                        range_trans = NFATransition(
                            lambda X, st=start, ed=end: X != ε_input and not (st <= X <= ed), end_state)
                    else:
                        range_trans = NFATransition(
                            lambda X, st=start, ed=end: X != ε_input and (st <= X <= ed), end_state)

                    start_state = NFAState(range_trans)
                    if not nfa:
                        nfa = NFA(start_state, end_state)
                    else:
                        if _not:
                            nfa = nfa + NFA(start_state, end_state)
                        else:
                            nfa = nfa | NFA(start_state, end_state)
                case _:
                    buf += self.consume()
        if len(buf) > 0:
            end_state = NFAState()
            if _not:
                start_state = NFAState(
                    NFATransition(lambda X, _buf=buf: X != ε_input and X not in _buf, end_state))
            else:
                start_state = NFAState(
                    NFATransition(lambda X, _buf=buf: X != ε_input and X in _buf, end_state))

            if not nfa:
                nfa = NFA(start_state, end_state)
            else:
                if _not:
                    nfa = nfa + NFA(start_state, end_state)
                else:
                    nfa = nfa | NFA(start_state, end_state)
            buf = ""
        assert nfa
        return nfa

    def peek(self) -> str | None:
        return self.pattern[self.pos] if self.pos < len(self.pattern) else None

    def consume(self, expected=None):
        if expected and self.pattern[self.pos] != expected:
            raise SyntaxError(f"Expected {expected} at position {
                              self.pos},but it is {self.pattern[self.pos]}")
        char = self.pattern[self.pos]
        self.pos += 1
        return char


class MyRe:
    def __init__(self, pattern):
        self.pattern = pattern
        self.parser = Parser(pattern)
        self.nfa = self.parser.parse_expr()

    def match(self, string):
        return self.nfa.match(string).is_accept()

    def __repr__(self):
        return f"MyRe({self.pattern})"

    def __str__(self):
        return f"/{self.pattern}/"

