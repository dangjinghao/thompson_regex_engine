from NFA import NFA, NFAState, NFATransition
from copy import deepcopy


class Parser:
    __endset = "|)]"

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
        while (peek := self.peek()) is not None and peek not in Parser.__endset:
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

    @staticmethod
    def match_method(_c: str, _not: bool, _l: list[str | tuple[str, str]]) -> bool:
        result = False
        for _m in _l:
            match _m:
                case [st, ed]:
                    if st <= _c <= ed:
                        result = True
                case str:
                    if _c in _m:
                        result = True

        return not result if _not else result

    def parse_char_class_content(self, _not=False) -> NFA:
        buf = ""
        match_list: list[str | tuple] = []
        while (seek := self.peek()) is not None and seek not in Parser.__endset:
            match seek:
                case "\\":
                    encoded_char = self.consume_encoded_char()
                    assert encoded_char
                    buf += encoded_char
                case "-":
                    self.consume("-")
                    match_list.append(buf[:-1])
                    start = buf[-1]
                    end = self.consume()
                    match_list.append((start, end))
                    buf = ""
                case _:
                    buf += self.consume()
        if len(buf) > 0:
            match_list.append(buf)
            buf = ""
        end_state = NFAState()
        start_state = NFAState(NFATransition(
            lambda x, _not=_not, _l=match_list: Parser.match_method(x, _not, _l), end_state))
        return NFA(start_state, end_state)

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

    def matchit(self, _s: str):
        return self.nfa.match(_s).is_accept()

    def find_accept_pos(self, _s: str) -> int:
        """ find the accept position of the string
            return -1 if not found
        """
        for i in range(len(_s)):
            self.nfa.move(_s[i])
            if self.nfa.is_accept():
                self.nfa.reset()
                return i
        self.nfa.reset()
        return -1

    def find_range(self, _s: str) -> tuple[int, int] | None:
        """ get the range of first matched string
            return None if not found
        """
        for st in range(len(_s)):
            if (accept_pos := self.find_accept_pos(_s[st:])) != -1:
                return st, st + accept_pos + 1
        return None

    def find(self, _s: str) -> str | None:
        if (_range := self.find_range(_s)) is not None:
            return _s[slice(*_range)]
        return None

    def find_all_range(self, _s: str) -> list[tuple[int, int]]:
        result = []
        st = 0
        while st < len(_s):
            if (accept_pos := self.find_accept_pos(_s[st:])) != -1:
                result.append((st, st + accept_pos + 1))
            else:
                accept_pos = 0
            st += accept_pos + 1
        return result

    def find_all(self, _s: str) -> list[str]:
        return list(map(lambda x: _s[slice(*x)], self.find_all_range(_s)))

    def replace(self, _s: str, new: str) -> str:
        pos_pair = self.find_range(_s)
        if pos_pair is not None:
            st, ed = pos_pair
            result = _s[:st] + new + _s[ed:]
            return result
        return _s

    def replace_all(self, _s: str, new: str) -> str:
        r = self.find_all_range(_s)
        for st, ed in reversed(r):  # to avoid the index change
            _s = _s[:st] + new + _s[ed:]
        return _s

    def __repr__(self):
        return f"MyRe({self.pattern})"

    def __str__(self):
        return f"/{self.pattern}/"

    @staticmethod
    def match(pattern: str, string: str) -> bool:
        return MyRe(pattern).matchit(string)

    @staticmethod
    def search(pattern: str, string: str) -> str | None:
        return MyRe(pattern).find(string)

    @staticmethod
    def findall(pattern: str, string: str) -> list[str]:
        return MyRe(pattern).find_all(string)
