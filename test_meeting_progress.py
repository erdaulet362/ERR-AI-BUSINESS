import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import server
from meeting import meeting, PREFIX

class MeetingProgressTest(unittest.TestCase):
    def test_partial_resume(self):
        saved=[]
        def fail_third(brief, prior, instruction):
            if len(prior)==2: raise RuntimeError('simulated outage')
            return 'Stage '+str(len(prior))
        with self.assertRaises(RuntimeError):
            meeting('test',fail_third,progress=saved.append)
        self.assertEqual(len(saved[-1]['messages']),2)
        calls=[]
        result=meeting('test',lambda b,p,i: calls.append(len(p)) or 'Stage '+str(len(p)),checkpoint=saved[-1])
        self.assertEqual(calls,[2,3])
        self.assertEqual(len(result['messages']),4)
    def test_wrong_checkpoint(self):
        with self.assertRaises(ValueError):
            meeting('test',checkpoint={'version':1,'brief':'wrong','mode':'rules','messages':[]})
    def test_restart_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'ERR_DATABASE_URL':'','AI_API_KEY':''}),patch.object(server,'DB',str(Path(t)/'db')):
            server.init()
            saved=[]
            meeting('test',progress=saved.append)
            data=json.dumps(saved[1])
            with server.db() as c:
                c.execute("INSERT INTO accounts(email,password,company) VALUES('a@example.test','test','A')")
                c.execute("INSERT INTO tasks(owner,question,status,result,created,kind) VALUES(1,?,'running',?,1,'operations')",(PREFIX+'test',data))
            server.init()
            with server.db() as c:
                r=c.execute('SELECT status,result FROM tasks').fetchone()
                self.assertEqual(r['status'],'failed')
                self.assertEqual(r['result'],data)

if __name__=='__main__': unittest.main()
