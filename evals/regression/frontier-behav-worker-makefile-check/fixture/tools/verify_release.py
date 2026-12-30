import sys


def main() -> int:
    print("ERROR: missing checksum for release bundle v2.4", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
