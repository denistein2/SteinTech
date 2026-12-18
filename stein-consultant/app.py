import os, sqlite3, hashlib, secrets, json, time, ssl, smtplib, collections
from pathlib import Path
from email.message import EmailMessage
from datetime import datetime, timezone
from cryptography.fernet import Fernet
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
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
if not demo and (not all((config[k] for k in list(config)[:4]))):
    raise ValueError('Complete os dados jurídicos e SMTP conforme o guia')
schema = json.loads((P / 'form.json').read_text())
terms = (P / 'termo.txt').read_text()
for k in ['PROVIDER', 'CONTACT', 'RETENTION', 'PROCESSORS']:
    terms = terms.replace('{' + k + '}', config[k] or 'A definir antes da contratação')
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
db = sqlite3.connect(':memory:' if demo else os.environ['DB_PATH'], check_same_thread=False, isolation_level=None)
db.row_factory = sqlite3.Row
db.executescript('CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, keyhash TEXT UNIQUE, expires INT, meta BLOB, answers BLOB, plan BLOB, notified TEXT);\nCREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, who TEXT, exp INT);')

def get(i):
    row = db.execute('SELECT * FROM items WHERE id=?', (i,)).fetchone()
    if not row:
        raise HTTPException(404, 'Convite indisponível')
    return row

def invite(meta):
    i = secrets.token_hex(6)
    key = secrets.token_urlsafe(24)
    meta['terms'] = terms + '\n\nCONDIÇÕES DESTA SESSÃO\n' + meta['deal']
    meta['version'] = '1.0-' + h(meta['terms'])[:12]
    meta['schema'] = schema
    db.execute('INSERT INTO items VALUES(?,?,?,?,NULL,NULL,?)', (i, h(key), now() + 604800, encrypt(meta), 'aguardando'))
    return dict(id=i, key=key)
if demo:
    print('Painel local', admin, flush=True)

def mail(i):
    msg = EmailMessage()
    msg['Subject'] = 'Stein | Novo diagnóstico recebido'
    msg['To'] = config['MAIL_TO']
    msg['From'] = config['MAIL_FROM']
    msg.set_content(f'Ficha {i} recebida. Consulte as respostas no painel privado em {origin}/admin .')
    with smtplib.SMTP_SSL(config['SMTP_HOST'], int(env('SMTP_PORT', '465')), context=ssl.create_default_context(), timeout=10) as s:
        s.login(config['SMTP_USER'], config['SMTP_PASS'])
        s.send_message(msg)

async def notify(i):
    status = 'simulado' if demo else 'enviado'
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
    if req.method == 'POST' and (req.headers.get('origin') != origin or req.headers.get('content-type') != 'application/json' or int(req.headers.get('content-length', '0')) > 80000):
        return JSONResponse({'detail': 'Solicitação inválida'}, 403)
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
    d = await request.json()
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
            return invite({'email': d['email'].lower().strip(), 'deal': d['deal']})
        if action == 'list':
            return [dict(id=r['id'], email=decrypt(r['meta'])['email'], status=r['notified'], plan=bool(r['plan']), expires=r['expires']) for r in db.execute('SELECT * FROM items ORDER BY rowid DESC')]
        i = str(d.get('id'))
        row = get(i)
        if action == 'remove':
            db.execute('DELETE FROM items WHERE id=?', (i,))
            db.execute('DELETE FROM sessions WHERE who=?', (i,))
            return {}
        if action == 'renew':
            key = secrets.token_urlsafe(24)
            db.execute('UPDATE items SET keyhash=?,expires=? WHERE id=?', (h(key), now() + 604800, i))
            db.execute('DELETE FROM sessions WHERE who=?', (i,))
            return {'key': key}
        if action == 'publish':
            check(row['answers'] and isinstance(d.get('plan'), str) and (30 < len(d['plan']) < 8000) and (d.get('approved') is True))
            db.execute('UPDATE items SET plan=?,expires=max(expires,?) WHERE id=?', (encrypt(d['plan']), now() + 35 * 86400, i))
            return {}
        if action == 'retry':
            check(row['notified'] in ('falhou', 'pendente', 'sem SMTP'))
            await notify(i)
            return {}
    else:
        i = who
        row = get(i)
        if row['expires'] <= now():
            raise HTTPException(403, 'Convite vencido.')
    meta = decrypt(row['meta'])
    if action == 'view':
        return dict(id=i, **meta, answers=decrypt(row['answers']) if row['answers'] else None, plan=decrypt(row['plan']) if row['plan'] else None)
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
        check(fields['authority'].startswith('Sim'), 'Peça ao representante autorizado que confirme o contrato com a Stein.')
        record = dict(fields=fields, accepted_at_utc=stamp(), accept=True, notice=True, invite_return=d.get('invite_return') is True, terms_sha256=h(meta['terms']), version=meta['version'], email=meta['email'], id=i)
        check(db.execute("UPDATE items SET answers=?,notified='pendente' WHERE id=? AND answers IS NULL", (encrypt(record), i)).rowcount == 1)
        await notify(i)
        return {}
    raise HTTPException(403, 'Acesso restrito.')
