import csv
import unittest
from collections import Counter
from audit import Router, calculate
from generate import ROOT, FRAMES

class AuditTests(unittest.TestCase):
    def test_increased_volume_can_hide_a_falling_rate(self):
        values = dict(old_success=100,old_total=1000,new_success=150,new_total=2000)
        self.assertEqual(calculate('rate_growth',values,50)['verdict'],'mismatch')
        self.assertEqual(calculate('rate_growth',values)['value'],'-25.00')
        self.assertEqual(calculate('point_change',values)['value'],'-2.50')
        self.assertEqual(calculate('relative_change',dict(old=100,new=150))['value'],'50.00')

    def test_denominators(self):
        inputs = dict(revenue=120,cost=90)
        self.assertEqual(calculate('markup',inputs)['value'],'33.33')
        self.assertEqual(calculate('margin',inputs,25)['verdict'],'match')
        self.assertEqual(calculate('share',dict(part=1,total=32))['value'],'3.13')
        pooled = dict(a_success=9,a_total=10,b_success=10,b_total=90)
        self.assertEqual(calculate('pooled_rate',pooled)['value'],'19.00')

    def test_reject_invalid(self):
        for x in [dict(part=4,total=2),dict(part=-2,total=10),dict(part=2),dict(part=2,total=0),
                  dict(part='NaN',total=5),dict(part='',total=5)]:
            with self.assertRaises(ValueError):
                calculate('share',x)
        with self.assertRaises(ValueError):
            calculate('rate_growth',dict(old_success=0,old_total=5,new_success=1,new_total=6))
        self.assertEqual(Router().predict('zzzzz'),(None,0))

    def test_balanced_disjoint_questions(self):
        seen = set()
        for split,count in [('train',288),('validation',72),('test',72)]:
            with (ROOT/'data'/f'{split}.csv').open(encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(Counter(x['response'] for x in rows),dict.fromkeys(FRAMES,count))
            for row in rows:
                self.assertNotIn(row['instruction'],seen)
                seen.add(row['instruction'])

if __name__=='__main__':
    unittest.main()
