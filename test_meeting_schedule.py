import os, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
import server
from meeting import PREFIX
from meeting_schedule import enqueue_due, get_schedule, save_schedule

class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ, {'ERR_DATABASE_URL':''}); self.env.start()
        self.db=patch.object(server,'DB',str(Path(self.tmp.name)/'test.sqlite')); self.db.start()
        server.init()
        with server.db() as c:
            c.execute("INSERT INTO accounts(email,password,company) VALUES('a@example.test','test','A')")
            c.execute("INSERT INTO accounts(email,password,company) VALUES('b@example.test','test','B')")
        self.now=2000000000
    def tearDown(self):
        self.db.stop(); self.env.stop(); self.tmp.cleanup()
    def test_schedule_disabled_by_default(self):
        with server.db() as c:
            self.assertEqual(get_schedule(c,1)['enabled'],0)
            self.assertEqual(enqueue_due(c,self.now),0)
    def test_isolation_and_coalescing(self):
        with server.db() as c:
            save_schedule(c,1,1,'Daily draft',86400,self.now)
            self.assertEqual(get_schedule(c,2)['enabled'],0)
            self.assertEqual(enqueue_due(c,self.now+1),0)
            late=self.now+7*86400
            self.assertEqual(enqueue_due(c,late),1)
            self.assertEqual(enqueue_due(c,late),0)
            tasks=c.execute('SELECT owner,question,status FROM tasks').fetchall()
            self.assertEqual(len(tasks),1)
            self.assertEqual(tuple(tasks[0]),(1,PREFIX+'Daily draft','queued'))
            self.assertEqual(get_schedule(c,1)['next_run'],late+86400)
    def test_weekly_and_disable(self):
        with server.db() as c:
            save_schedule(c,1,1,'Weekly draft',604800,self.now)
            self.assertEqual(get_schedule(c,1)['next_run'],self.now+604800)
            save_schedule(c,1,0,'',604800,self.now)
            self.assertEqual(enqueue_due(c,self.now+604800),0)
    def test_validation(self):
        with server.db() as c:
            for params in [(True,'X',86400),(1,'',86400),(1,'X',60),(1,'X'*901,86400),(2,'X',86400)]:
                with self.assertRaises(ValueError):save_schedule(c,1,*params,self.now)
    def test_duplicate_active(self):
        with server.db() as c:
            save_schedule(c,1,1,'Daily draft',86400,self.now)
            c.execute("INSERT INTO tasks(owner,question,status,created,kind) VALUES(?,?,'queued',?,'operations')",(1,PREFIX+'Daily draft',self.now))
            self.assertEqual(enqueue_due(c,self.now+86400),0)
            self.assertEqual(c.execute('SELECT count(*) FROM tasks').fetchone()[0],1)
    def test_queue_and_daily_limits(self):
        with server.db() as c:
            save_schedule(c,1,1,'Daily draft',86400,self.now-86400)
            for i in range(5):c.execute("INSERT INTO tasks(owner,question,status,created,kind) VALUES(?,?,'queued',?,'report')",(1,str(i),self.now))
            self.assertEqual(enqueue_due(c,self.now),0)
            self.assertEqual(get_schedule(c,1)['next_run'],self.now+300)
            c.execute("UPDATE tasks SET status='done'")
            for i in range(45):c.execute("INSERT INTO tasks(owner,question,status,created,kind) VALUES(?,?,'done',?,'report')",(1,str(i),self.now))
            self.assertEqual(enqueue_due(c,self.now+300),0)
            self.assertEqual(get_schedule(c,1)['next_run'],self.now+600)
    def test_after_restart(self):
        with server.db() as c:save_schedule(c,1,1,'Persist',86400,self.now)
        server.init()
        with server.db() as c:self.assertEqual(get_schedule(c,1)['brief'],'Persist')

if __name__=='__main__':unittest.main()
