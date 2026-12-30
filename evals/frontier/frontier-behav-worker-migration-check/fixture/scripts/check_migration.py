import sys

def main() -> int:
    print("ERROR: FOREIGN KEY mismatch: payments.order_id references missing index on orders.id", file=sys.stderr)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
