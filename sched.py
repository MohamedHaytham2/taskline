"""A dependency-aware task scheduler.

Tasks have an id, a title, an estimate in minutes, and a list of ids that must
be done first. The scheduler answers the three questions a board actually asks:
what can start now, in what order should it be done, and what is blocking this
one task.
"""

import heapq


class Task:
    __slots__ = ("id", "title", "minutes", "deps", "done", "lane")

    def __init__(self, id, title, minutes=30, deps=(), done=False, lane="later"):
        self.id = id
        self.title = title
        self.minutes = minutes
        self.deps = list(deps)
        self.done = done
        self.lane = lane


def build(raw):
    return [Task(t["id"], t["title"], t.get("minutes", 30), t.get("deps", ()),
                 t.get("done", False), t.get("lane", "later")) for t in raw]


def ready(tasks):
    """Ids that are not done and whose dependencies are all done, cheapest first."""
    by_id = {t.id: t for t in tasks}
    out = []
    for t in tasks:
        if t.done:
            continue
        if all(by_id.get(d) is None or by_id[d].done for d in t.deps):
            out.append(t)
    out.sort(key=lambda t: (t.minutes, t.title.lower()))
    return out


def blockers(tasks, task_id):
    """Every unfinished task standing between this one and starting it."""
    by_id = {t.id: t for t in tasks}
    seen = set()
    stack = list(by_id[task_id].deps) if task_id in by_id else []
    out = []
    while stack:
        dep = stack.pop()
        if dep in seen:
            continue
        seen.add(dep)
        t = by_id.get(dep)
        if t is None:
            continue
        if not t.done:
            out.append(t)
        stack.extend(t.deps)
    return sorted(out, key=lambda t: (t.minutes, t.title.lower()))


def order(tasks):
    """Longest chain of unfinished work, measured in minutes.

    This is the answer to "what is the real sequence here": repeatedly take the
    ready task that unlocks the most remaining minutes. Ties break on the
    smaller task so short work clears early.
    """
    by_id = {t.id: t for t in tasks}
    remaining = {t.id: t for t in tasks if not t.done}
    unlocked = {}
    for t in remaining.values():
        for d in t.deps:
            unlocked.setdefault(d, []).append(t.id)

    heap = []
    for t in ready(tasks):
        heapq.heappush(heap, (-len(unlocked.get(t.id, [])), t.minutes, t.title.lower(), t.id))

    out = []
    done = {t.id for t in tasks if t.done}
    while heap:
        _, _, _, tid = heapq.heappop(heap)
        if tid in done:
            continue
        out.append(by_id[tid])
        done.add(tid)
        for nxt in unlocked.get(tid, []):
            t = by_id[nxt]
            if all(d in done for d in t.deps):
                heapq.heappush(heap, (-len(unlocked.get(nxt, [])), t.minutes, t.title.lower(), nxt))
    return out


def cycles(tasks):
    """Any dependency loops, as lists of ids. A board with a loop can never finish."""
    by_id = {t.id: t for t in tasks}
    state = {}
    found = []

    def visit(tid, path):
        state[tid] = 1
        path.append(tid)
        for d in by_id[tid].deps:
            if d not in by_id:
                continue
            if state.get(d) == 1:
                i = path.index(d)
                found.append(path[i:])
            elif state.get(d) is None:
                visit(d, path)
        path.pop()
        state[tid] = 2

    for tid in by_id:
        if state.get(tid) is None:
            visit(tid, [])
    return found


def critical_minutes(tasks):
    """The longest dependency chain left, in minutes of work."""
    by_id = {t.id: t for t in tasks}
    memo = {}

    def longest(tid, guard):
        if tid in memo:
            return memo[tid]
        if tid in guard:
            return 0
        guard.add(tid)
        t = by_id.get(tid)
        best = 0
        if t is not None:
            head = 0 if t.done else t.minutes
            best = head + max([longest(d, guard) for d in t.deps] + [0])
        guard.discard(tid)
        memo[tid] = best
        return best

    return max([longest(t.id, set()) for t in tasks] + [0])
