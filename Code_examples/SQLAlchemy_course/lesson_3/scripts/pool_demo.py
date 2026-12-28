from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import sleep

from sqlalchemy import create_engine, text
from sqlalchemy.exc import TimeoutError

from bank.db import engine, url


if __name__ == "__main__":
    pids = []
    for _ in range(3):
        with engine.begin() as conn:
            pids.append(conn.scalar(text("SELECT pg_backend_pid()")))
    print("sequential PIDs:", pids)

    limited = create_engine(url, pool_size=2, max_overflow=0, pool_timeout=0.2)
    ready = Barrier(20, timeout=10) #барьер который откроется для 20 поток одновременно когда именно столько потоков до него дойдут

    def work(_):
        ready.wait()
        try:
            with limited.begin() as conn:
                pid = conn.scalar(text("SELECT pg_backend_pid()"))
                sleep(0.6)
                return pid
        except TimeoutError:
            return "TimeoutError"

    try:
        with ThreadPoolExecutor(max_workers=20) as threads:
            results = list(threads.map(work, range(20)))
        print("parallel results:", results)
        assert "TimeoutError" in results
    finally:
        limited.dispose()
