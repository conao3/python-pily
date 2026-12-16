import argparse
import sys
from collections.abc import Sequence

from . import rep, types


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pily", description="Read Lisp S-expressions."
    )
    parser.add_argument("-e", "--expression", help="read one or more forms and exit")
    args = parser.parse_args(argv)

    if args.expression is not None:
        try:
            forms = rep.read_all(args.expression)
        except (types.ReaderError, NotImplementedError) as error:
            print(f"pily: {error}", file=sys.stderr)
            return 1
        for form in forms:
            print(form)
        return 0

    while True:
        try:
            line = input("pily> ")
        except EOFError:
            return 0
        except KeyboardInterrupt:
            print(file=sys.stderr)
            return 130

        try:
            result = rep.rep(line)
        except (types.ReaderError, NotImplementedError) as error:
            print(f"pily: {error}", file=sys.stderr)
            continue
        if result is not None:
            print(result)


if __name__ == "__main__":
    sys.exit(main())
