"""Regressão isolada sem rede, sem credenciais e sem arquivo de produção."""
import json
import os
import re
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

if __name__!='__main__':
    raise unittest.SkipTest('Rodar diretamente em processo isolado')
os.environ['DEMO']='1'
from fastapi.testclient import TestClient
os.environ['STEIN_TEST']='1'
import app as service
from diagnostic import diagnose, validate

def browser():
    return TestClient(service.app,headers={'Origin':service.origin})

def post(client,action,**kwargs):
    return client.post('/api/'+action,json=kwargs)

def ok(client,action,**kwargs):
    r=post(client,action,**kwargs)
    assert r.is_success,(action,r.status_code,r.text[:140])
    return r.json()

def ui_sample():
    # Extrai apenas as duas constantes locais que alimentam o botão de demonstração.
    html=Path('index.html').read_text()
    segment=html.split('const sample=')[1].split('async function simulate')[0]
    result=subprocess.check_output(['node','-e','const sample='+segment+'console.log(JSON.stringify({...sample,...example}))'])
    return json.loads(result)

class Regression(unittest.TestCase):
    def setUp(self):
        self.admin=browser()
        ok(self.admin,'login',admin=True,key=service.admin)
        self.full=ui_sample()

    def fresh(self,kind='full',email='ficticio@example.org'):
        i=ok(self.admin,'invite',email=email,deal='Sessão de teste fictícia, sem cobrança',kind=kind)
        c=browser()
        ok(c,'login',email=email,key=i['key'])
        v=ok(c,'view')
        return i,c,v

    def submit(self,c,v,values):
        ok(c,'submit',id=v['id'],version=v['version'],rev=v['rev'],accept=True,notice=True,fields=values)

    def test_example(self):
        d=diagnose(self.full,'full')
        self.assertEqual((d['hours'],d['cost'],d['maturity'],d['evaluated']),('73,6','2.576','1,9',9))
        self.assertEqual([r['month'] for r in d['ranking']],['43,3','17,3','13,0'])
        self.assertEqual(len(d['top']),3)
        self.assertEqual(d['pilot']['priority'],'P1')
        self.assertIn(d['pilot']['stop'],d['plan'])
        self.assertNotIn('P0',[r['priority'] for r in d['opportunities']])

    def test_null_and_zero(self):
        f=dict(task1='Organizar lista',m0='0',m1='Não sei avaliar',hours1='0')
        d=diagnose(f,'full')
        self.assertEqual((d['hours'],d['cost'],d['maturity'],d['evaluated']),('0,0',None,'0,0',1))
        d=diagnose({'task1':'Atender','rate':'15'},'full')
        self.assertIsNone(d['maturity'])
        self.assertIsNone(d['cost'])
        self.assertIsNone(d['hours'])
        d=diagnose(dict(self.full,hours1='',rate=''),'full')
        self.assertTrue(d['partial'])
        self.assertEqual(d['hours'],'30,3')
        self.assertIsNone(d['cost'])

    def test_quality(self):
        d=diagnose(dict(self.full,critical='Sim',incident='',limits='sim',pain='Atraso de'),'full')
        self.assertNotEqual(d['pilot']['priority'],'P0')
        self.assertIn('Observar',d['pilot']['solution'])
        self.assertTrue(any('limite' in q for q in d['gaps']))
        self.assertTrue(any('travou' in q for q in d['gaps']))
        d=diagnose(dict(self.full,critical='Sim',incident='Serviço indisponível em todas as lojas'),'full')
        self.assertEqual(d['pilot']['priority'],'P0')
        self.assertIn('Suspender',d['plan'])
        for bad in ['-2','nan','2.008','1.5.0','1e99']:
            with self.assertRaises(ValueError):
                validate({'task1':'Tarefa','hours1':bad})

    def test_resume_and_isolation(self):
        i,c,v=self.fresh()
        j,o,_=self.fresh(email='outra@example.org')
        params=dict(id=i['id'],version=v['version'],rev=0,step=1,fields={'name':'SOMENTE-RASCUNHO'})
        ok(c,'draft',**params)
        self.assertNotIn(b'SOMENTE-RASCUNHO',service.get(v['id'])['draft'])
        self.assertNotIn('draft',ok(self.admin,'view',id=i['id']))
        self.assertIsNone(ok(o,'view',id=i['id'])['draft'])
        self.assertEqual(post(o,'draft',**params).status_code,409)
        self.assertEqual(post(c,'draft',**params).status_code,409)
        ok(c,'logout')
        c=browser()
        ok(c,'login',key=i['key'],email=v['email'])
        back=ok(c,'view')
        self.assertEqual(back['draft']['step'],1)
        self.assertEqual(back['draft']['fields'],params['fields'])
        self.assertEqual(post(c,'submit',id=i['id'],rev=1,fields=self.full,accept=False,notice=True,version=v['version']).status_code,400)
        self.submit(c,back,self.full)
        self.assertIsNone(service.get(i['id'])['draft'])
        self.assertFalse(post(c,'draft',**dict(params,rev=1)).is_success)
        self.assertIsNone(ok(o,'view')['answers'])

    def test_private(self):
        i,c,v=self.fresh()
        self.submit(c,v,self.full)
        view=ok(self.admin,'view',id=v['id'])
        self.assertEqual(view['diagnostic']['cost'],'2.576')
        self.assertIsNone(ok(c,'view')['plan'])
        for name in ['diagnostic','notes','labels','note_rev']:
            self.assertNotIn(name,ok(c,'view'))
        payload=dict(id=v['id'],notes={'wrong':'SOMENTE-INTERNO','date':'2030-01-10'},rev=0)
        self.assertEqual(post(c,'notes',**payload).status_code,403)
        ok(self.admin,'notes',**payload)
        self.assertEqual(post(self.admin,'notes',**payload).status_code,409)
        self.assertEqual(ok(self.admin,'view',id=v['id'])['notes'],payload['notes'])
        self.assertNotIn(b'SOMENTE-INTERNO',service.get(v['id'])['notes'])
        self.assertFalse(post(self.admin,'publish',id=v['id'],plan=view['diagnostic']['plan'],approved=False).is_success)
        ok(self.admin,'publish',id=v['id'],plan=view['diagnostic']['plan'],approved=True)
        self.assertEqual(ok(c,'view')['plan'],view['diagnostic']['plan'])
        self.assertNotIn('SOMENTE-INTERNO',str(ok(c,'view')))

    def test_ui(self):
        records=[]
        for kind in ['short','full','classic']:
            i,c,v=self.fresh(kind)
            self.submit(c,v,self.full)
            records.append(ok(self.admin,'view',id=i['id']))
        output=subprocess.check_output(['node','teste-painel.cjs'],input=json.dumps(records),text=True)
        values=json.loads(output)
        self.assertEqual(len(values),3)
        for record,fields in zip(records,values):
            i,c,v=self.fresh(record['kind'])
            ok(c,'draft',id=i['id'],rev=0,step=1,fields=fields,version=v['version'])
            self.submit(c,ok(c,'view'),fields)

    def test_guards(self):
        c=browser()
        self.assertEqual(post(c,'view').status_code,401)
        self.assertEqual(c.post('/api/login',json={},headers={'Origin':'https://outro.example.org'}).status_code,403)
        self.assertEqual(c.post('/api/login',json={'key':'X'*81000}).status_code,413)
        i,c,v=self.fresh()
        service.db.execute('UPDATE items SET expires=0 WHERE id=?',(i['id'],))
        self.assertEqual(post(c,'view').status_code,403)
        self.assertEqual(post(c,'draft',id=i['id'],rev=0,version=v['version'],fields={},step=0).status_code,403)
        for name in ['A definir antes da contratação','PENDENTE','  ']:
            self.assertTrue(service.incomplete(name))

    def test_short(self):
        i,c,v=self.fresh('short')
        self.assertEqual(len(v['schema']),2)
        self.assertIn('UaizyChat',str(v['schema']))
        self.assertNotIn('task1',str(v['schema']))
        self.submit(c,v,self.full)
        d=ok(self.admin,'view',id=i['id'])['diagnostic']
        self.assertIsNone(d['cost'])
        self.assertTrue(d['pilot']['stop'])

    def test_pdf(self):
        i,c,v=self.fresh()
        j,o,_=self.fresh(email='outra@example.org')
        self.submit(c,v,dict(self.full,phone='PRIVADO-TEL',revenue='PRIVADO-FAT',name='Texto <b> fictício & final'))
        ok(self.admin,'notes',id=v['id'],notes={'product':'SEGREDO-INTERNO'},rev=0)
        self.assertFalse(post(o,'pdf',id=i['id']).is_success)
        r=post(c,'pdf',id=i['id'])
        self.assertEqual(r.headers['Content-Type'],'application/pdf')
        self.assertEqual(r.content[:4],b'%PDF')
        import shutil
        if not shutil.which('pdftotext'):
            self.skipTest('Para inspecionar o conteúdo, instalar poppler-utils')
        def extract():
            return subprocess.check_output(['pdftotext','-','-'],input=post(c,'pdf',id=i['id']).content).decode()
        txt=extract()
        for val in ['127.0.0.1','PRIVADO-TEL','PRIVADO-FAT','SEGREDO-INTERNO','Plano liberado']:
            self.assertNotIn(val,txt)
        for val in ['Brasília','fictício','final','DEMO','SHA-256']:
            self.assertIn(val,txt)
        ok(self.admin,'publish',id=i['id'],plan='Plano liberado para testar o documento depois de revisar.',approved=True)
        self.assertIn('Plano liberado',extract())

    def test_mail(self):
        i,c,v=self.fresh()
        self.assertEqual(post(c,'send_invite',id=i['id'],approved=True).status_code,403)
        self.assertFalse(post(self.admin,'send_invite',id=i['id']).is_success)
        with patch('app.smtplib.SMTP_SSL') as smtp:
            self.assertEqual(ok(self.admin,'send_invite',id=i['id'],approved=True)['status'],'simulado')
            self.assertFalse(post(self.admin,'send_invite',id=i['id'],approved=True).is_success)
            self.submit(c,v,self.full)
            smtp.assert_not_called()
            with patch.dict(service.config,{'MAIL_FROM':'origem@example.org','MAIL_TO':'destino@example.org'}):
                service.mail(i['id'],v['email'])
                service.mail(i['id'])
                messages=[a.args[0] for a in smtp.return_value.__enter__.return_value.send_message.call_args_list]
                self.assertEqual(len(messages),2)
                self.assertIn('/admin',messages[1].get_content())
                self.assertNotIn('/admin',messages[0].get_content())
                self.assertNotIn(v['email'],messages[1].as_string())
                for m in messages:
                    self.assertNotIn(i['key'],m.get_content())
                    self.assertNotIn(self.full['name'],m.get_content())

    def test_old_record(self):
        i,c,v=self.fresh('classic')
        before=service.get(i['id'])
        meta=service.decrypt(before['meta'])
        meta.pop('kind')
        service.db.execute('UPDATE items SET meta=? WHERE id=?',(service.encrypt(meta),i['id']))
        self.submit(c,v,self.full)
        self.assertEqual(ok(c,'view')['terms'],v['terms'])
        self.assertTrue(ok(self.admin,'view',id=i['id'])['diagnostic'])

if __name__=='__main__':
    unittest.main(verbosity=2)
