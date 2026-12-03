"""Check concurrent /next against a queue prefilled with student-000 and up."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--count", type=int, default=200)
    args = parser.parse_args()
    start = Event()

    def take():
        start.wait()
        request = Request(args.url.rstrip("/") + "/next", data=b"", method="POST")
        try:
            with urlopen(request, timeout=60) as response:
                return response.status, response.read().decode()
        except HTTPError as error:
            return error.code, error.read().decode()
        except (URLError, OSError) as error:
            return 0, str(error)

    with ThreadPoolExecutor(max_workers=args.count) as pool:
        futures = [pool.submit(take) for _ in range(args.count)]
        start.set()
        results = [future.result() for future in futures]

    expected = Counter(f"student-{index:03d}" for index in range(args.count))
    actual = Counter(name for status, name in results if status == 200)
    final = take()
    print(f"Successful: {actual.total()}/{args.count}")
    print(f"Missing: {dict(expected - actual)}")
    print(f"Extra: {dict(actual - expected)}")
    print(f"Errors: {[result for result in results if result[0] != 200]}")
    print(f"Final: {final[0]} {final[1]}")
    return 0 if actual == expected and final == (404, "empty") else 1


if __name__ == "__main__":
    raise SystemExit(main())
