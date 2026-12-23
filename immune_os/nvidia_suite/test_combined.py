import unittest
from .combined import combine
class ConsensusTests(unittest.TestCase):
    def test_vote_matrix(self):
        for a in ('allow','block','uncertain',None):
            for b in ('allow','block','uncertain',None):
                x={} if a is None else {'decision':a}
                y={} if b is None else {'decision':b}
                expected='block' if 'block' in (a,b) else 'allow' if a==b=='allow' else 'uncertain'
                self.assertEqual(combine(x,y),expected)
