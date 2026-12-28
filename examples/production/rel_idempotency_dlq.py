import hashlib
import json
import sqlite3


class CreditLedger:
    # Reserves each idempotency key atomically in SQLite first.
    def __init__(self, start_balance=20):
        self.balance = start_balance
        self.db = sqlite3.connect(":memory:")
        self.db.execute(
            "CREATE TABLE keys ("
            "idem_key TEXT PRIMARY KEY, "
            "req_hash TEXT NOT NULL, "
            "receipt TEXT)"
        )

    def charge(self, user_id, amount, idem_key):
        payload = json.dumps(
            {"user": user_id, "amount": amount}, sort_keys=True
        )
        req_hash = hashlib.sha256(payload.encode()).hexdigest()

        # Reserve the key atomically before running the charge.
        try:
            self.db.execute(
                "INSERT INTO keys (idem_key, req_hash) "
                "VALUES (?, ?)",
                (idem_key, req_hash),
            )
            self.db.commit()
        except sqlite3.IntegrityError:
            row = self.db.execute(
                "SELECT req_hash, receipt FROM keys "
                "WHERE idem_key = ?",
                (idem_key,),
            ).fetchone()
            if row[0] != req_hash:
                raise ValueError("Idempotency key reused wrongly")
            if row[1] is None:
                raise ValueError("In progress, try again later")
            saved = json.loads(row[1])
            return {**saved, "replayed": True}

        if amount > self.balance:
            # Nothing was charged, so free the key for a later try.
            self.db.execute(
                "DELETE FROM keys WHERE idem_key = ?", (idem_key,)
            )
            self.db.commit()
            raise ValueError("Not enough credits")
        self.balance -= amount
        receipt = {
            "user": user_id,
            "charged": amount,
            "balance": self.balance,
            "replayed": False,
        }
        self.db.execute(
            "UPDATE keys SET receipt = ? WHERE idem_key = ?",
            (json.dumps(receipt), idem_key),
        )
        self.db.commit()
        return receipt


class JobRunner:
    # Retries jobs with backoff and moves failures to a DLQ.
    def __init__(self, max_attempts=3, sleep_fn=None):
        self.max_attempts = max_attempts
        self.sleep_fn = sleep_fn or (lambda _s: None)
        self.queue = []
        self.done = []
        self.dead_letter = []

    def add(self, job_id, task_name):
        self.queue.append(
            {"id": job_id, "task": task_name, "tries": 0}
        )

    def run_all(self, worker_fn):
        while self.queue:
            job = self.queue.pop(0)
            job["tries"] += 1
            try:
                worker_fn(job)
                self.done.append(job["id"])
            except Exception as err:
                if job["tries"] < self.max_attempts:
                    wait = 1.0 * (2 ** (job["tries"] - 1))
                    self.sleep_fn(wait)
                    self.queue.append(job)
                else:
                    self.dead_letter.append({
                        "id": job["id"],
                        "tries": job["tries"],
                        "error": str(err),
                    })


def main():
    # Part 1: Atomic idempotency key protects a charge.
    ledger = CreditLedger(start_balance=20)
    r1 = ledger.charge("alice", 5, idem_key="req-101")
    r2 = ledger.charge("alice", 5, idem_key="req-101")
    print("First charge:", r1)
    print("Retry charge:", r2)

    try:
        ledger.charge("alice", 10, idem_key="req-101")
    except ValueError as err:
        print("Changed body:", err)

    # Part 2: Background job runner with backoff and a DLQ.
    waits = []
    runner = JobRunner(max_attempts=3, sleep_fn=waits.append)
    runner.add("job-1", "index_doc")
    runner.add("job-2", "bad_pdf")
    attempts = {"job-1": 0, "job-2": 0}

    def handle_job(job):
        attempts[job["id"]] += 1
        if job["id"] == "job-1" and attempts["job-1"] == 1:
            raise TimeoutError("vector store timeout")
        if job["id"] == "job-2":
            raise ValueError("corrupt PDF header")

    runner.run_all(handle_job)
    print("Job waits:", waits)
    print("Done jobs:", runner.done)
    print("Dead-letter:", runner.dead_letter)


if __name__ == "__main__":
    main()
