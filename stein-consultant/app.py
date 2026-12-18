import os, sqlite3, hashlib, secrets, json, time, ssl, smtplib, collections
from pathlib import Path
from email.message import EmailMessage
from datetime import datetime, timezone, date
from cryptography.fernet import Fernet
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from diagnostic import questionnaire, validate, diagnose, NOTES
from receipt import receipt
import re
from starlette.concurrency import run_in_threadpool
os.umask(63)
P = Path(__file__).parent
env = os.environ.get
demo = env('DEMO') == '1'
origin = 'http://127.0.0.1:8765' if demo else os.environ['ORIGIN']
if not demo and (not origin.startswith('https://')):
    raise ValueError('ORIGIN HTTPS obrigatório')
admin = secrets.token_urlsafe(32) if demo else os.environ['ADMIN_KEY']
if len(admin) < 32:
    raise ValueError('ADMIN_KEY deve ser aleatória e longa')
cipher = Fernet(Fernet.generate_key() if demo else os.environ['DATA_KEY'].encode())

def encrypt(x):
    return cipher.encrypt(json.dumps(x, ensure_ascii=False).encode())

def decrypt(x):
    return json.loads(cipher.decrypt(x))

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def now():
    return int(time.time())

def stamp():
    return datetime.now(timezone.utc).isoformat()
config = {k: env(k, '') for k in ['PROVIDER', 'CONTACT', 'RETENTION', 'PROCESSORS', 'SMTP_HOST', 'SMTP_USER', 'SMTP_PASS', 'MAIL_TO', 'MAIL_FROM']}
smtp_ready = all((config[k] for k in list(config)[4:]))
def incomplete(value):
    return not value.strip() or any(t in value.casefold() for t in ('a definir','preencher aqui','todo:', 'pendente', 'a confirmar'))

if not demo and any(incomplete(config[k]) for k in list(config)[:4]):
    raise ValueError('Complete os dados do prestador e da privacidade conforme o guia')
schema = json.loads((P / 'form.json').read_text())
terms = (P / 'termo.txt').read_text()
for k in ['PROVIDER', 'CONTACT', 'RETENTION', 'PROCESSORS']:
    terms = terms.replace('{' + k + '}', 'Exemplo fictício para testes locais' if demo else config[k].strip())
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
db = sqlite3.connect(':memory:' if demo else os.environ['DB_PATH'], check_same_thread=False, isolation_level=None)
db.row_factory = sqlite3.Row
db.executescript('CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, keyhash TEXT UNIQUE, expires INT, meta BLOB, answers BLOB, plan BLOB, notified TEXT);\nCREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, who TEXT, exp INT);')

# Alteração aditiva e idempotente. Convites existentes mantêm o questionário e o termo.
columns={r['name'] for r in db.execute('PRAGMA table_info(items)')}
for col,typ in [('draft','BLOB'),('rev','INTEGER NOT NULL DEFAULT 0'),('notes','BLOB'),
                ('note_rev','INTEGER NOT NULL DEFAULT 0'),('invitation','TEXT')]:
    if col not in columns:
        db.execute(f'ALTER TABLE items ADD COLUMN {col} {typ}')

def get(i):
    row = db.execute('SELECT * FROM items WHERE id=?', (i,)).fetchone()
    if not row:
        raise HTTPException(404, 'Convite indisponível')
    return row

def invite(meta):
    i = secrets.token_hex(6)
    key = secrets.token_urlsafe(24)
    meta['terms'] = terms + '\n\nCONDIÇÕES DESTA SESSÃO\n' + meta['deal']
    meta['version'] = '2.0-' + h(meta['terms'])[:12]
    meta['schema'] = questionnaire(schema, meta['kind'])
    db.execute('INSERT INTO items(id,keyhash,expires,meta,answers,plan,notified) VALUES(?,?,?,?,NULL,NULL,?)', (i, h(key), now() + 604800, encrypt(meta), 'aguardando'))
    return dict(id=i, key=key)
if demo and env('STEIN_TEST') != '1':
    print('Painel local', admin, flush=True)

def mail(i, destination=None):
    msg = EmailMessage()
    msg['Subject'] = 'Stein | Convite para a consultoria' if destination else 'Stein | Novo diagnóstico recebido'
    msg['To'] = destination or config['MAIL_TO']
    msg['From'] = config['MAIL_FROM']
    if destination:
        msg.set_content(f'Acesse {origin}/ com este e-mail. A Stein fornecerá a chave em canal separado. Não envie senhas nem dados de terceiros.')
    else:
        msg.set_content(f'Ficha {i} recebida. Consulte as respostas no painel privado em {origin}/admin .')
    with smtplib.SMTP_SSL(config['SMTP_HOST'], int(env('SMTP_PORT', '465')), context=ssl.create_default_context(), timeout=10) as s:
        s.login(config['SMTP_USER'], config['SMTP_PASS'])
        s.send_message(msg)

async def notify(i):
    status = 'simulado' if demo else 'aceito pelo SMTP'
    if not demo and (not smtp_ready):
        status = 'sem SMTP'
    elif not demo:
        try:
            await run_in_threadpool(mail, i)
        except Exception:
            status = 'falhou'
    db.execute('UPDATE items SET notified=? WHERE id=?', (status, i))

def check(cond, msg='Confira o preenchimento'):
    if not cond:
        raise HTTPException(400, msg)

@app.middleware('http')
async def guard(req, call):
    if req.method == 'POST':
        length = req.headers.get('content-length', '')
        if req.headers.get('origin') != origin or req.headers.get('content-type') != 'application/json':
            return JSONResponse({'detail': 'Solicitação inválida'}, 403)
        if not re.fullmatch(r'[0-9]{1,6}',length) or int(length)>80000:
            return JSONResponse({'detail': 'Solicitação sem tamanho válido ou acima de 80 KB'}, 413)
    r = await call(req)
    r.headers.update({'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff', 'X-Robots-Tag': 'noindex', 'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-NEWSALT'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'".replace('NEWSALT', getattr(req.state, 'nonce', 'none'))})
    return r

@app.get('/')
@app.get('/admin')
def home(request: Request):
    request.state.nonce = secrets.token_hex(16)
    return HTMLResponse((P / 'index.html').read_text().replace('<script>', '<script nonce="' + request.state.nonce + '">').replace('const sandbox=false', 'const sandbox=' + str(demo).lower()))
attempts = collections.defaultdict(list)

@app.post('/api/{action}')
async def api(action: str, request: Request):
    try:
        d = await request.json()
    except ValueError:
        raise HTTPException(400, 'JSON inválido')
    check(isinstance(d, dict))
    simulated = demo and request.headers.get('x-stein-demo') == 'client'
    cookie = 'stein_sample' if simulated else 'stein'
    token = h(request.cookies.get(cookie, ''))
    db.execute('DELETE FROM sessions WHERE exp<=?', (now(),))
    if action == 'login':
        ip = request.client.host
        attempts[ip] = [x for x in attempts[ip] if x > now() - 600]
        if len(attempts[ip]) >= 10:
            raise HTTPException(429, 'Espere dez minutos e tente novamente.')
        key = str(d.get('key', '')).strip()
        if not simulated and d.get('admin') and secrets.compare_digest(h(key), h(admin)):
            who = 'admin'
        else:
            row = db.execute('SELECT * FROM items WHERE keyhash=? AND expires>?', (h(key), now())).fetchone()
            if d.get('admin') or not row or str(d.get('email', '')).lower().strip() != decrypt(row['meta'])['email']:
                attempts[ip].append(now())
                raise HTTPException(403, 'Dados inválidos ou convite vencido.')
            who = row['id']
        raw = secrets.token_urlsafe(32)
        db.execute('INSERT INTO sessions VALUES(?,?,?)', (h(raw), who, now() + 3600))
        r = JSONResponse({'ok': True})
        r.set_cookie(cookie, raw, httponly=True, secure=not demo, samesite='strict', max_age=3600)
        return r
    auth = db.execute('SELECT who FROM sessions WHERE token=?', (token,)).fetchone()
    if not auth:
        raise HTTPException(401, 'Entre novamente.')
    who = auth['who']
    if action == 'logout':
        db.execute('DELETE FROM sessions WHERE token=?', (token,))
        r = JSONResponse({})
        r.delete_cookie(cookie)
        return r
    if who == 'admin':
        if action == 'invite':
            check(all((isinstance(d.get(k), str) and 3 <= len(d[k].strip()) <= 2200 for k in ('email', 'deal'))) and '@' in d['email'])
            kind=d.get('kind','classic')
            check(kind in ('classic','short','full'))
            email=d['email'].strip().lower()
            check(len(email)<=254 and re.fullmatch(r"[a-z0-9._%+~-]+@[a-z0-9.-]+[.][a-z]{2,}",email),'Confira o e-mail')
            return invite({'email': email, 'deal': d['deal'].strip(), 'kind':kind})
        if action == 'list':
            return [dict(id=r['id'], email=decrypt(r['meta'])['email'], status=r['notified'], invitation=r['invitation'], ready=bool(r['answers']), plan=bool(r['plan']), expires=r['expires']) for r in db.execute('SELECT * FROM items ORDER BY rowid DESC')]
        i = str(d.get('id'))
        row = get(i)
        if action == 'send_invite':
            check(d.get('approved') is True and not row['answers'] and row['expires']>now())
            check(not row['invitation'] or row['invitation']=='falhou', 'Convite já processado. Confira o painel.')
            if not demo:
                check(smtp_ready,'Configure o SMTP antes do envio.')
            db.execute("UPDATE items SET invitation='pendente' WHERE id=?", (i,))
            status='simulado' if demo else 'aceito pelo SMTP'
            if not demo:
                try:
                    await run_in_threadpool(mail,i,decrypt(row['meta'])['email'])
                except Exception:
                    status='falhou'
            db.execute('UPDATE items SET invitation=? WHERE id=? AND keyhash=?',(status,i,row['keyhash']))
            return {'status':status}
        if action == 'notes':
            notes=d.get('notes')
            check(row['answers'] and isinstance(notes,dict) and set(notes)<=set(NOTES))
            check(all(isinstance(v,str) and len(v)<=1000 for v in notes.values()))
            if notes.get('date'):
                try:
                    date.fromisoformat(notes['date'])
                except ValueError:
                    raise HTTPException(400, 'Data inválida')
            check(type(d.get('rev')) is int)
            if not db.execute('UPDATE items SET notes=?,note_rev=note_rev+1 WHERE id=? AND note_rev=?',
                              (encrypt(notes),i,d['rev'])).rowcount:
                raise HTTPException(409,'Anotações alteradas em outra aba. Reabra a ficha.')
            return {'rev':row['note_rev']+1}
        if action == 'remove':
            db.execute('DELETE FROM items WHERE id=?', (i,))
            db.execute('DELETE FROM sessions WHERE who=?', (i,))
            return {}
        if action == 'renew':
            key = secrets.token_urlsafe(24)
            db.execute('UPDATE items SET keyhash=?,expires=?,invitation=NULL WHERE id=?', (h(key), now() + 604800, i))
            db.execute('DELETE FROM sessions WHERE who=?', (i,))
            return {'key': key}
        if action == 'publish':
            check(row['answers'] and isinstance(d.get('plan'), str) and (30 < len(d['plan']) < 8000) and (d.get('approved') is True))
            db.execute('UPDATE items SET plan=?,expires=max(expires,?) WHERE id=?', (encrypt(d['plan']), now() + 35 * 86400, i))
            return {}
        if action == 'retry':
            check(row['answers'] and row['notified'] in ('falhou', 'pendente', 'sem SMTP'))
            await notify(i)
            return {}
    else:
        i = who
        row = get(i)
        if row['expires'] <= now():
            raise HTTPException(403, 'Convite vencido.')
    meta = decrypt(row['meta'])
    record=decrypt(row['answers']) if row['answers'] else None
    released=decrypt(row['plan']) if row['plan'] else None
    if action=='pdf':
        check(record and d.get('id')==i)
        return Response(await run_in_threadpool(receipt,meta,record,released,demo),media_type='application/pdf',
                        headers={'Content-Disposition':f'attachment; filename="Stein-{i}.pdf"'})
    if action == 'view':
        result=dict(id=i, **meta, answers=record, plan=released)
        if who == 'admin' and record:
            result.update(diagnostic=diagnose(record['fields'],meta.get('kind','classic')),
                          notes=decrypt(row['notes']) if row['notes'] else {},note_rev=row['note_rev'],labels=NOTES)
        if who != 'admin' and not record:
            result.update(rev=row['rev'],draft=decrypt(row['draft']) if row['draft'] else None)
        return result
    if who!='admin' and action in ('draft','submit'):
        if d.get('id') != i or type(d.get('rev')) is not int or d['rev']!=row['rev']:
            raise HTTPException(409,'Ficha alterada ou sessão trocada. Entre de novo antes de continuar.')
    if who!='admin' and action=='draft':
        check(not record and meta['version']==d.get('version'),'Confira a versão da ficha.')
        step=d.get('step')
        check(type(step) is int and 0<=step<=len(meta['schema']))
        fields=d.get('fields')
        allowed={q[0] for _,qs in meta['schema'] for q in qs}
        check(isinstance(fields,dict) and set(fields)<=allowed)
        check(all(isinstance(v,str) and len(v)<=1200 for v in fields.values()))
        draft=encrypt(dict(fields=fields,step=step,updated=stamp()))
        if not db.execute('UPDATE items SET draft=?,rev=rev+1 WHERE id=? AND answers IS NULL AND rev=?',
                          (draft,i,row['rev'])).rowcount:
            raise HTTPException(409,'Rascunho desatualizado.')
        return {'rev':row['rev']+1}
    if who != 'admin' and action == 'submit':
        check(not row['answers'], 'Ficha já enviada.')
        check(d.get('accept') is True and d.get('notice') is True and (meta['version'] == d.get('version')), 'Confira os termos.')
        a = d.get('fields')
        check(isinstance(a, dict))
        fields = {}
        for title, questions in meta['schema']:
            for k, label, t, required in questions:
                val = a.get(k, '')
                check(isinstance(val, str) and len(val) <= 1200 and (not required or val.strip()) and (not isinstance(t, list) or val in t or (not val)), label)
                fields[k] = val.strip()
        try:
            validate(fields)
        except ValueError as exc:
            raise HTTPException(400,str(exc))
        check(fields['authority'].startswith('Sim'), 'Peça ao representante autorizado que confirme o contrato com a Stein.')
        record = dict(fields=fields, accepted_at_utc=stamp(), accept=True, notice=True, invite_return=d.get('invite_return') is True, terms_sha256=h(meta['terms']), version=meta['version'], email=meta['email'], id=i)
        check(db.execute("UPDATE items SET answers=?,draft=NULL,notified='pendente' WHERE id=? AND answers IS NULL AND rev=?", (encrypt(record), i, d['rev'])).rowcount == 1)
        await notify(i)
        return {}
    raise HTTPException(403, 'Acesso restrito.')
