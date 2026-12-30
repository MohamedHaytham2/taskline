# Taskline

A task board that refuses work you cannot start. Drag a card and the board checks the dependencies first: if something has to happen before it, the card stays where it is and names what is in the way.

## How to run

```
python3 app.py
```

Open http://127.0.0.1:8098. Python 3.8 or newer, standard library only, no build step, no database. `python3 bench.py` regenerates `results.json`.

## What it does

Three lanes: Now, Next, Later. Every task has an estimate in minutes and a list of tasks that must be done first. The left rail shows what can start right now, how many minutes of work are left, and the longest dependency chain, which is the number that actually tells you when the project ends.

- **Drag to Now** is refused when a dependency is unfinished. The card shakes, the board names the blockers, and nothing moves.
- **Ticking a task done** recomputes the ready list immediately, so finishing one card unlocks the next.
- **New board** generates a fresh 25-task board from a seed.

## How the ordering works

`sched.py` is plain Python, no graph library:

1. `ready()` collects unfinished tasks whose dependencies are all done, cheapest first.
2. `order()` is a topological walk with a greedy tie-break: at each step take the ready task that unlocks the most remaining work, then the smallest task. Tasks in a cycle are simply never emitted.
3. `blockers()` walks the dependency closure to answer "what is actually standing in the way", which is what the refusal message shows.
4. `critical_minutes()` is the longest chain of unfinished work, in minutes, which is the honest answer to "how much work is left" for anything with parallelism.

## Measured

Two hundred generated boards of twenty-five tasks each, from `results.json`:

| what | value |
| --- | --- |
| order violations by the scheduler | 0 |
| order violations when the same boards are sorted by size | 3,263 |
| boards where sorting by size breaks a dependency | 200 / 200 |
| mean time to order a board | 0.045 ms |
| p95 | 0.054 ms |
| mean time to compute the ready set | 0.009 ms |

The comparison is the point: a board without dependency handling looks fine and quietly lets you start work that cannot be finished. Sorting by size breaks a dependency on every single one of these boards, 3,263 times in total.

## Limitations

- Board state lives in memory on the server, so restarting the process loses your board. There is no database and no accounts.
- Estimates are plain minutes with no calendar, no working hours and no capacity model, so the critical path is a lower bound, not a delivery date.
- One person only. No assignees, no comments, no history, no undo beyond reloading the board.
- The generated boards are synthetic: dependencies are random, not modelled on a real project.
- Cycles are detected and reported by the API, but the board has no UI for editing dependencies yet, so you cannot create one from the page.

## In plain language

If someone asks what this is: it is a to-do board that knows which jobs depend on other jobs. You can drag a card into "now", but if something it needs is not finished, the board will not let you pretend you can start, and it tells you what to do first. Under the hood it is a sorting rule that never puts a job before the jobs it needs, and it is checked against two hundred made-up projects to make sure that rule actually holds.

## Files

- `sched.py` ready set, ordering, blockers, cycles, critical path
- `bench.py` the two-hundred-board benchmark, writes `results.json`
- `app.py` the standard-library server and the small JSON API the page uses
- `static/` the board: rail, three lanes, drag and drop, refusal message
- `test_sched.py` unit tests
