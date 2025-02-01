# myre

A `Thompson` regex engine(status move through $\epsilon$-closure without any traceback support).

# notification
- every NFA should ends with only one accept state.
- only supports one method `match`
# BNF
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
