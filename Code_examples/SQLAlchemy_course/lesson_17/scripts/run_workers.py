import argparse
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import text, update

from bank.db import SessionLocal
from bank.models import Outbox
from bank.outbox import claim, complete


def run_workers(workers=3, *, ids=None):
    def drain(worker_id):
        finished = []
        while job := claim(ids=ids):
            print(f"worker {worker_id}: {job.message}")
            if complete(job):
                finished.append(job.id)
        return finished

    with ThreadPoolExecutor(max_workers=workers) as threads:
        return [job_id for jobs in threads.map(drain, range(1, workers + 1)) for job_id in jobs]


def demo(workers):
    with SessionLocal.begin() as session:
        jobs = [Outbox(message=f"demo:{n}") for n in range(12)]
        session.add_all(jobs)
        session.flush()
        ids = [job.id for job in jobs]

    old = claim(ids=ids)
    assert old is not None
    with SessionLocal.begin() as session:
        session.execute(update(Outbox).where(Outbox.id == old.id).values(
            lease_until=text("clock_timestamp() - interval '1 second'")
        ))
    replacement = claim(ids=ids)
    assert replacement is not None and replacement.id == old.id and replacement.token != old.token
    assert not complete(old)
    assert complete(replacement)
    assert sorted(run_workers(workers, ids=ids) + [replacement.id]) == sorted(ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.demo:
        demo(args.workers)
    else:
        print("done:", len(run_workers(args.workers)))
