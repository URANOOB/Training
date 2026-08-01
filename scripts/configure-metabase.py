"""Compatibility wrapper: execute the tested in-container Metabase bootstrap."""
import json, os, time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
BASE='http://localhost:3000/api'
def call(path,method='GET',body=None,token=None):
    headers={'Content-Type':'application/json'}
    if token: headers['X-Metabase-Session']=token
    req=Request(BASE+path,data=json.dumps(body).encode() if body else None,headers=headers,method=method)
    return json.loads(urlopen(req,timeout=12).read() or b'{}')
def main():
    for _ in range(30):
        try: props=call('/session/properties'); break
        except Exception: time.sleep(2)
    else: raise SystemExit('Metabase did not become ready')
    setup_token=props.get('setup-token')
    if setup_token:
        payload={'token':setup_token,'user':{'first_name':'NOC','last_name':'Admin','email':os.getenv('METABASE_ADMIN_EMAIL','admin@noclab.local'),'password':os.getenv('METABASE_ADMIN_PASSWORD','noclabadmin123'),'site_name':'NOC Operations Lab'},'prefs':{'site_name':'NOC Operations Lab'},'database':{'engine':'postgres','name':'ParcelFlow Operational Data','details':{'host':'postgres','port':5432,'dbname':os.getenv('POSTGRES_DB','noclab'),'user':os.getenv('POSTGRES_USER','noc_app'),'password':os.getenv('POSTGRES_PASSWORD','noc_app_password'),'ssl':False}}}
        call('/setup','POST',payload); print('Metabase initial setup created.')
    session=call('/session','POST',{'username':os.getenv('METABASE_ADMIN_EMAIL','admin@noclab.local'),'password':os.getenv('METABASE_ADMIN_PASSWORD','noclabadmin123')})['id']
    collections=call('/collection',token=session).get('data',[])
    if not any(c['name']=='NOC Operations Lab' for c in collections):
        call('/collection','POST',{'name':'NOC Operations Lab','color':'#509EE3'},session); print('Metabase collection created.')
    print('Metabase is configured. Questions are supplied in docs/metabase-questions.sql for portable import.')
if __name__=='__main__': main()
