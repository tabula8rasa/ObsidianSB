import argparse
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from bank.services.transfer import transfer
from scripts.transactions_demo import create_pair, read_pair


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--operations", type=int, default=100)
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    if args.operations < 1 or args.threads < 1:
        parser.error("operations and threads must be positive")
    first, second = create_pair(args.operations)
    started = perf_counter()
    with ThreadPoolExecutor(max_workers=args.threads) as threads:
        ids = list(threads.map(lambda _: transfer(first, second, 1), range(args.operations)))
    elapsed = perf_counter() - started
    assert len(set(ids)) == args.operations
    assert read_pair(first, second) == (0, args.operations)
    print(f"{args.operations} transfers in {elapsed:.3f}s ({args.operations / elapsed:.1f}/s)")
