import os
if __name__ != '__main__':
    raise SystemExit('Execute python teste.py em processo isolado')
os.environ['DEMO'] = '1'
os.environ['STEIN_TEST']='1'
from app import app, admin, origin
from fastapi.testclient import TestClient

def client():
    return TestClient(app, headers={'origin': origin})
a, c, o = (client(), client(), client())

def post(w, action, **d):
    return w.post('/api/' + action, json=d)
assert post(a, 'login', admin=True, key=admin).is_success

def new(email):
    return post(a, 'invite', email=email, deal='Sessão de teste').json()
i = new('a@example.org')
j = new('b@example.org')
assert post(c, 'login', email='x@example.org', key=i['key']).status_code == 403
for w, x, email in [(c, i, 'a@example.org'), (o, j, 'b@example.org')]:
    assert post(w, 'login', email=email, key=x['key']).is_success
v = post(c, 'view', id=j['id']).json()
assert v['id'] == i['id'] and post(o, 'list').status_code == 403
fields = {k: t[0] if type(t) == list else 'teste' for title, qs in v['schema'] for k, l, t, r in qs}
s = dict(id=i['id'], rev=0,fields=fields, version=v['version'], notice=True, accept=False)
assert post(c, 'submit', **s).status_code == 400
s['accept'] = True
assert post(c, 'submit', **s).is_success
assert post(c, 'submit', **s).status_code == 400
assert post(a, 'view', id=i['id']).json()['answers']['fields'] == fields
assert post(c, 'publish', approved=True, plan='Teste' * 10).status_code == 403
assert post(a, 'publish', approved=True, plan='Teste' * 10, id=i['id']).is_success
assert post(c, 'view').json()['plan'] == 'Teste' * 10
assert post(o, 'view', id=i['id']).json()['plan'] == None
assert post(a, 'renew', id=i['id']).is_success and post(c, 'view').status_code == 401

# A simulação usa a sessão do cliente sem substituir a do consultor.
sample = new('demo@example.org')
def simulation(action, **payload):
    return a.post('/api/' + action, json=payload, headers={'X-Stein-Demo': 'client'})
assert simulation('view').status_code == 401
assert simulation('login', admin=True, key=admin).status_code == 403
assert simulation('login', email='demo@example.org', key=sample['key']).is_success
assert simulation('view').json()['id'] == sample['id']
assert simulation('list').status_code == 403
s['id']=sample['id']
assert simulation('submit', **s).is_success
assert simulation('logout').is_success
assert simulation('view').status_code == 401
assert post(a, 'view', id=sample['id']).json()['answers']['notice']
assert post(a, 'list').is_success
print('OK')
