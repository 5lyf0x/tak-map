#!/usr/bin/env python3
"""Offline end-to-end Handler routing simulation for i005 Mesh authorization.
Uses no real secrets, network, or persistent /var/lib/tak-map state.
"""
import io, json, unittest
import tak_dashboard as m

class FakeStore:
    def __init__(self):
        self.enrolled=False; self.enabled=True; self.leave_count=0
    def status(self):
        return {'ok':True,'enrolled':self.enrolled,'meshEnabled':self.enabled,'name':'Synthetic'}
    def group(self):
        if not self.enrolled:return None
        return {'groupId':'00000000-0000-0000-0000-000000000001','name':'Synthetic','key':'QUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUE='}
    def create(self,name):
        if self.enrolled:raise ValueError('Leave the current Mesh before creating another')
        self.enrolled=True
        return {'ok':True,'invite':'XTM1:SYNTHETIC','name':name}
    def join(self,invite):
        if self.enrolled:raise ValueError('Leave the current Mesh before joining another')
        self.enrolled=True
        return {'ok':True,'name':'Synthetic'}
    def leave(self):
        self.enrolled=False;self.leave_count+=1
        return {'ok':True,'note':'Journals preserved'}
    def set_mesh_enabled(self, enabled):
        if type(enabled) is not bool:raise ValueError('Mesh enabled must be a boolean')
        self.enabled=enabled
        return {'ok':True,'meshEnabled':enabled}
    def create_mission(self,name):
        return {'ok':True,'missionId':'00000000-0000-0000-0000-000000000001','missionName':name,'invite':'XMS1:SYNTHETIC'}
    def mission_invite(self,mission_id):return 'XMS1:SYNTHETIC'
    def mission_list(self):return [{'mission':'00000000-0000-0000-0000-000000000001','name':'Synthetic'}]
    def mission_join(self,invite):return {'ok':True,'missionName':'Synthetic'}
    def mission_enabled(self,mission,enabled):return {'ok':True,'enabled':enabled}
class FakeTransport:
    def __init__(self):self.closed=False
    def status(self):return {'ok':True,'authenticatedPeers':0}
    def _close(self):self.closed=True

class MeshI005Tests(unittest.TestCase):
    def setUp(self):
        self.original_store,self.original_net=m.TOKEN_MESH_I660,m.TOKEN_MESH_NETWORK_I660
        m.TOKEN_MESH_I660=FakeStore()
        m.TOKEN_MESH_NETWORK_I660=FakeTransport()
        self.addCleanup(lambda:setattr(m,'TOKEN_MESH_I660',self.original_store))
        self.addCleanup(lambda:setattr(m,'TOKEN_MESH_NETWORK_I660',self.original_net))

    def request(self,method,path,payload=None,authenticated=True,secure=True,
                must_change=False,origin='https://tak.example:9444',content_type='application/json'):
        h=m.Handler.__new__(m.Handler)
        h.path=path
        h.command=method
        headers={'Host':'tak.example','Content-Type':content_type}
        if origin is not None:headers['Origin']=origin
        h.headers=headers
        h._tak_map_auth_ok=lambda:authenticated
        h._tak_map_session=lambda:{'username':'ordinary_user','is_admin':False,'must_change_password':must_change}
        h._is_secure_request=lambda:secure
        h._auth_ok=lambda: (_ for _ in ()).throw(AssertionError('Dashboard auth checked unexpectedly'))
        h._require_tak_map_login=lambda:({'ok':False,'error':'TAK Map login required','auth_required':True},401)
        def capture(val,code=200,headers=None):
            h._last_response=(val,code)
            return h._last_response
        h._send_json=capture
        data=json.dumps(payload or {}).encode()
        h.rfile=io.BytesIO(data)
        h.headers['Content-Length']=str(len(data))
        result=(h.do_GET() if method=='GET' else h.do_POST())
        return result if isinstance(result,tuple) else getattr(h,'_last_response',None)

    def assert_status(self,method,path,status,payload=None,**kwargs):
        response=self.request(method,path,payload,**kwargs)
        self.assertIsInstance(response,tuple,(method,path,response))
        self.assertEqual(response[1],status,(method,path,response))
        return response[0]

    def test_ordinary_local_and_ots_user_no_dashboard_can_use_all_mesh_actions(self):
        for user_type in ('local','ots'):
            with self.subTest(user_type=user_type):
                self.assertTrue(self.assert_status('POST','/api/tak-map/mesh/create',200,{'name':'Synthetic'})['ok'])
                self.assert_status('GET','/api/tak-map/mesh/status',200)
                self.assert_status('GET','/api/tak-map/mesh/invite',200)
                self.assert_status('POST','/api/tak-map/mesh/mission-create',200,{'name':'Synthetic'})
                self.assert_status('POST','/api/tak-map/mesh/mission-invite',200,{'missionId':'00000000-0000-0000-0000-000000000001'})
                self.assert_status('POST','/api/tak-map/mesh/mission-join',200,{'token':'XMS1:SYNTHETIC'})
                self.assert_status('POST','/api/tak-map/mesh/mission-enable',200,{'missionId':'synthetic','enabled':True})
                self.assert_status('POST','/api/tak-map/mesh/control',200,{'enabled':False})
                self.assert_status('POST','/api/tak-map/mesh/control',200,{'enabled':True})
                self.assert_status('POST','/api/tak-map/mesh/leave',200,{'confirm':True})
                self.assert_status('POST','/api/tak-map/mesh/join',200,{'token':'XTM1:SYNTHETIC'})
                self.assert_status('POST','/api/tak-map/mesh/leave',200,{'confirm':True})

    def test_security_and_guard_matrix(self):
        for method,path,body in (
            ('GET','/api/tak-map/mesh/invite',None),
            ('POST','/api/tak-map/mesh/create',{'name':'Synthetic'}),
            ('POST','/api/tak-map/mesh/control',{'enabled':False}),
        ):
            with self.subTest(method=method,path=path):
                self.assert_status(method,path,401,body,authenticated=False)
                self.assert_status(method,path,403,body,secure=False)
                self.assert_status(method,path,428,body,must_change=True)
                if method=='POST':
                    self.assert_status(method,path,415,body,content_type='text/plain')
                    self.assert_status(method,path,403,body,origin='https://evil.example')
                    self.assert_status(method,path,403,body,origin='http://tak.example')
        self.assert_status('GET','/api/tak-map/mesh/status',401,authenticated=False)
        self.assert_status('GET','/api/tak-map/mesh/status',200)
        self.assert_status('GET','/api/tak-map/mesh/objects',401,authenticated=False)

    def test_existing_enrollment_and_leave_confirmation(self):
        self.assert_status('POST','/api/tak-map/mesh/create',200,{'name':'Synthetic'})
        self.assert_status('POST','/api/tak-map/mesh/create',400,{'name':'Another'})
        self.assert_status('POST','/api/tak-map/mesh/join',400,{'token':'XTM1:SYNTHETIC'})
        self.assert_status('POST','/api/tak-map/mesh/leave',400,{'confirm':False})
        self.assertTrue(m.TOKEN_MESH_I660.enrolled)
        self.assert_status('POST','/api/tak-map/mesh/leave',200,{'confirm':True})
        self.assertFalse(m.TOKEN_MESH_I660.enrolled)

if __name__=='__main__':unittest.main()
