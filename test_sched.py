import unittest

import bench
import sched as S


class SchedTests(unittest.TestCase):
    def test_order_respects_dependencies(self):
        raw = [{"id": "a", "title": "A", "minutes": 30, "deps": []},
               {"id": "b", "title": "B", "minutes": 15, "deps": ["a"]},
               {"id": "c", "title": "C", "minutes": 10, "deps": ["b"]}]
        seq = [t.id for t in S.order(S.build(raw))]
        self.assertEqual(seq, ["a", "b", "c"])

    def test_done_dependency_unblocks(self):
        raw = [{"id": "a", "title": "A", "done": True}, {"id": "b", "title": "B", "deps": ["a"]}]
        tasks = S.build(raw)
        self.assertEqual([t.id for t in S.ready(tasks)], ["b"])

    def test_blockers_lists_the_whole_chain(self):
        raw = [{"id": "a", "title": "A"}, {"id": "b", "title": "B", "deps": ["a"]},
               {"id": "c", "title": "C", "deps": ["b"]}]
        self.assertEqual([t.id for t in S.blockers(S.build(raw), "c")], ["a", "b"])

    def test_cycle_is_found(self):
        raw = [{"id": "a", "title": "A", "deps": ["b"]}, {"id": "b", "title": "B", "deps": ["a"]}]
        self.assertTrue(S.cycles(S.build(raw)))

    def test_generated_boards_have_no_violations(self):
        for seed in range(1, 8):
            tasks = S.build(bench.make_board(seed))
            self.assertEqual(bench.violations(tasks, S.order(tasks)), 0)

    def test_critical_minutes_counts_the_longest_chain(self):
        raw = [{"id": "a", "title": "A", "minutes": 30},
               {"id": "b", "title": "B", "minutes": 20, "deps": ["a"]},
               {"id": "c", "title": "C", "minutes": 5}]
        self.assertEqual(S.critical_minutes(S.build(raw)), 50)


if __name__ == "__main__":
    unittest.main()
