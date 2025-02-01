# myre

A `Thompson` regex engine(status move through $\epsilon$-closure without any traceback support).

## notification

- Every NFA should ends with only one accept state.
```python
new_end = NFAState()
new_start = NFAState(NFATransition(_c, new_end))
NFA(new_start, new_end)
```
- Currently,only one method `match` is supported.

## BNF
```
expr ::= alt
alt ::= factor-concat ("|" factor-concat)* 
factor-concat ::= factor+
factor ::= term quantifier?
quantifier ::= "*" | "+" | "?"
term ::= char | char-class | sub-expr ｜ "."
sub-expr ::= "(" expr ")"
char-class ::= "[" "^"? char-class-content "]"
char-class-content ::= (char-range | chars)+
chars ::= char chars| ε
char-range ::= char "-" char
```

## Example
```python
is_match:bool = MyRe("[^a-zA-Z]a?b*c+").match("@abc")
```

## todo list
- traceback type engine support
- `find` method support
- `replace` method support
- `{n<,<m>>}` quantifier support