"""Real local catalog and native CoT round trip for range rings."""
import pytest

def test_range_rings_local_and_wire(tmp_path, monkeypatch):
    import tak_dashboard as t
    from token_mesh_api_i006 import range_rings_save,local_feature,feature_revision,serialize_feature,parse_properties,feature_kind
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path);monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{}})
    hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'));ns=vars(t)
    uid='local-'+'a'*32
    d=dict(version=1,center=[34,-118],ringCount=4,spacing_m=1609.344,displayUnits='mi',labels=True,labelDirections=['N','E'])
    p=dict(uid=uid,name='Test rings',definition=d,style=dict(stroke='#85cefa',strokeOpacity=.85,weight=2,lineStyle='dashed'))
    try:
        out,status=range_rings_save(ns,hub,p);assert status==200 and out['ok'],out
        f=local_feature(ns,uid);assert feature_kind(ns,f)=='AREA' and f['range_rings']==d,f
        raw=serialize_feature(ns,f,'AREA',uid,hub.device);parsed=parse_properties(raw,'AREA');assert parsed['geometry']=='range_rings';assert parsed['properties']['range_rings']==d;assert parsed['properties']['lineStyle']=='dashed';assert len(parsed['coords'])>=96
        assert range_rings_save(ns,hub,p)[0]['unchanged']
        mid=hub.create('Test mesh')['meshId'];store=hub.get(mid).store;published=store.local('AREA',uid,raw);assert published['ok']
        with store._db() as db:head=store._head(db,mid,'AREA',uid);assert head and parse_properties(bytes(head['payload']),'AREA')['properties']['range_rings']==d
        p['revision']=feature_revision(ns,f);p['definition']=dict(d,ringCount=5);p['name']='Edited rings';assert range_rings_save(ns,hub,p)[0]['ok'];f2=local_feature(ns,uid);assert f2['range_rings']['ringCount']==5 and f2['name']=='Edited rings'
        with store._db() as db:head=store._head(db,mid,'AREA',uid);assert parse_properties(bytes(head['payload']),'AREA')['properties']['range_rings']['ringCount']==5
        remote=dict(p,meshId=mid,opId=head['op_id'],generation=store.generation,definition=dict(d,ringCount=6));assert range_rings_save(ns,hub,remote)[0]['ok']
        with store._db() as db:head=store._head(db,mid,'AREA',uid);assert parse_properties(bytes(head['payload']),'AREA')['properties']['range_rings']['ringCount']==6
        p['name']='Stale';with_error=False
        try:range_rings_save(ns,hub,p)
        except ValueError:with_error=True
        assert with_error
        assert len(t.load_json_file(t.TAK_MAP_IMPORT_FILE,{})['imports'])==1
    finally:hub.stop()
