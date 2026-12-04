"""Tests for the query-identity and split assumptions used by the overlap audit."""
import unittest

from common.workload import parse_line
from evaluation.audit_overlap import partition_queries, query_key


class OverlapTests(unittest.TestCase):
    def test_query_order_and_label_do_not_change_identity(self):
        a = parse_line(0, "title t,movie_info mi#t.id=mi.movie_id#t.kind_id,=,1,mi.info_type_id,=,2#10")
        b = parse_line(7, "movie_info mi,title t#t.id=mi.movie_id#mi.info_type_id,=,2,t.kind_id,=,1#99")
        self.assertEqual(query_key(a), query_key(b))

    def test_different_predicate_is_not_a_match(self):
        a = parse_line(0, "title t##t.kind_id,=,1#10")
        b = parse_line(0, "title t##t.kind_id,=,2#10")
        self.assertNotEqual(query_key(a), query_key(b))

    def test_split_matches_current_loader(self):
        train, validation = partition_queries(list(range(110)), 100)
        self.assertEqual(train, list(range(90)))
        self.assertEqual(validation, list(range(90, 100)))
        with self.assertRaises(ValueError):
            partition_queries([1, 2], 100)


if __name__ == "__main__":
    unittest.main()
