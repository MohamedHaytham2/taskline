"""Measure the scheduler on generated boards.

Two claims are checked, not assumed:
  1. the order it returns never puts a task before something it depends on;
  2. sorting the same tasks by size instead (the obvious thing a board does when
     it has no dependency handling) does violate that, often.
"""

import json
import random
import time

import sched as S

BOARDS = 200
TASKS = 25


def make_board(seed):
    rnd = random.Random(seed)
    ids = ["t%02d" % i for i in range(TASKS)]
    raw = []
    for i, tid in enumerate(ids):
        deps = []
        for j in range(i):
            if rnd.random() < 0.18:
                deps.append(ids[j])
        raw.append({
            "id": tid,
            "title": "Task %02d" % i,
            "minutes": rnd.choice([5, 10, 15, 30, 45, 60, 90]),
            "deps": deps,
            "done": rnd.random() < 0.15,
        })
    return raw


def violations(tasks, seq):
    """How many times a task appears before an unfinished dependency."""
    done = {t.id for t in tasks if t.done}
    pos = {t.id: i for i, t in enumerate(seq)}
    bad = 0
    for t in tasks:
        if t.done:
            continue
        for d in t.deps:
            if d in done:
                continue
            if d in pos and pos[d] > pos[t.id]:
                bad += 1
    return bad


def run():
    times = []
    ready_times = []
    bad_ours = 0
    bad_naive = 0
    boards_with_naive_error = 0
    cycles_found = 0
    longest = 0

    for seed in range(1, BOARDS + 1):
        raw = make_board(seed)
        tasks = S.build(raw)

        t0 = time.perf_counter()
        seq = S.order(tasks)
        times.append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        S.ready(tasks)
        ready_times.append((time.perf_counter() - t0) * 1000.0)

        bad_ours += violations(tasks, seq)

        naive = sorted([t for t in tasks if not t.done], key=lambda t: t.minutes)
        v = violations(tasks, naive)
        bad_naive += v
        if v:
            boards_with_naive_error += 1

        if S.cycles(tasks):
            cycles_found += 1
        longest = max(longest, S.critical_minutes(tasks))

    times.sort()
    ready_times.sort()
    results = {
        "boards": BOARDS,
        "tasks_per_board": TASKS,
        "order_violations_scheduler": bad_ours,
        "order_violations_sorted_by_size": bad_naive,
        "boards_where_size_order_breaks_a_dependency": boards_with_naive_error,
        "boards_with_a_cycle": cycles_found,
        "mean_order_ms": round(sum(times) / len(times), 3),
        "p95_order_ms": round(times[int(len(times) * 0.95) - 1], 3),
        "mean_ready_ms": round(sum(ready_times) / len(ready_times), 3),
        "longest_chain_minutes": longest,
    }
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    run()
