import unittest,uuid
from test_mesh_i006 import Test as Base,event
class TestI009(Base):
    def test_history_and_receipt(self):
        uid=str(uuid.uuid4());a=self.sa.local('POINT',uid,event(uid,'First'));b=self.sa.local('POINT',uid,event(uid,'Second'))
        j=self.sa.journal(uid_filter=uid,kind_filter='POINT');self.assertEqual(j['total'],2);self.assertEqual(j['entries'][0]['previousName'],'First');self.assertEqual(j['entries'][0]['revisionCount'],2);self.assertIn('Name',[c['field'] for c in j['entries'][0]['changes']]);self.assertEqual(self.sa.journal(search='First')['total'],2)
        self.assertEqual(self.sa.delivery_state(self.mid,[self.sb.device_uid()])['pendingOperations'],2)
        for op,label in [(a,'First'),(b,'Second')]:self.sb.receive(op['operation'],event(uid,label))
        self.sa.record_peer_summary(self.sb.device_uid(),self.sb.summary(self.mid));self.assertEqual(self.sa.delivery_state(self.mid,[self.sb.device_uid()])['pendingOperations'],0)
if __name__=='__main__':unittest.main()
