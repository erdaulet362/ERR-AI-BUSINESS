import unittest
from business_skills import operations, STEPS
class WorkflowTests(unittest.TestCase):
    def test_order_and_result(self):
        calls=[]
        def dispatch(kind):
            calls.append(kind)
            return "checked " + kind
        result=operations(dispatch)
        self.assertEqual(tuple(calls),STEPS)
        self.assertIn("quality-gate: checked quality",result)
        self.assertIn("Адамның тексеруі қажет",result)
    def test_fail_closed(self):
        calls=[]
        def dispatch(kind):
            calls.append(kind)
            if kind=="inventory":
                raise RuntimeError("check failed")
            return "ok"
        with self.assertRaises(RuntimeError):
            operations(dispatch)
        self.assertEqual(calls,["report","inventory"])
    def test_empty_result_rejected(self):
        with self.assertRaises(ValueError):
            operations(lambda kind:" ")
if __name__=="__main__":
    unittest.main()
