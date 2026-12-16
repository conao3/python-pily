<p align="center"><img src="docs/assets/banner.png" alt="pily: A Lisp reader and REPL written in Python" width="880"></p>

<p align="center"><strong>A Lisp reader and REPL written in Python</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-pily" alt="License"></a> <a href="https://github.com/conao3/python-pily/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-pily?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>

<h1>pily</h1>

Pily reads Lisp S-expressions into an abstract syntax tree (AST) built from Pydantic models. It recognizes integers, floating-point numbers, double-quoted strings, symbols, quotes, nested lists, and dotted pairs. Semicolon comments are ignored outside strings. Pily reads and displays forms; it does not evaluate Lisp code.

## Installation

```bash
pip install pily
```

Or install from source using Poetry:

```bash
git clone https://github.com/conao3/python-pily.git
cd python-pily
poetry install
```

## Usage

### Interactive REPL

Run `pily` or `python -m pily` to start the REPL. It displays the first form on each line. A reader error is reported without ending the session; send EOF to quit.

```text
pily> (+ 1 2)
car=ValueSymbol(name='+') cdr=ValueCons(car=ValueInteger(value=1), cdr=ValueCons(car=ValueInteger(value=2), cdr=ValueSymbol(name='nil')))
pily> (left . right)
car=ValueSymbol(name='left') cdr=ValueSymbol(name='right')
pily> "a string"
value='a string'
```

### Batch input

Use `-e` or `--expression` to read every form in a string without opening a prompt. Each form is printed on its own line, including top-level `nil`. Invalid input produces a diagnostic on stderr and exits with status 1, without printing partial results.

```console
$ pily --expression '42 "ready"'
value=42
value='ready'
```

### Python API

```python
from pily import rep

first = rep.read("(a b c)")
forms = rep.read_all("42 ; ignore this comment\n '(a . b) nil")
```

`rep.read()` reads only the first form. For compatibility, it returns `None` for empty input or a top-level `nil` (including `()`). `rep.read_all()` reads the complete input and returns a list of Pydantic values, with explicit `nil` kept as a symbol. Malformed forms raise `pily.types.ReaderError`; unsupported reader syntax raises `NotImplementedError`.

## Requirements

- Python 3.11 or newer
- pydantic
- more-itertools

## Development

Run the offline test suite and type check after installing the Poetry dependencies:

```bash
poetry run python -m unittest discover -s tests
poetry run mypy src tests
```

## License

Apache-2.0
