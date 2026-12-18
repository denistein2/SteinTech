"""Cópia em PDF sem depender dos cabeçalhos de impressão do navegador."""
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph

def receipt(meta, record, released, demo):
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,topMargin=70,bottomMargin=56,leftMargin=44,rightMargin=44,
                          title='Stein Consultant | Registro da sessão',author='Stein Technology')
    def stamp(c,doc):
        c.setFillColor(HexColor('#115950'))
        c.setFont('Helvetica-Bold',11)
        c.drawString(44,803,'STEIN TECHNOLOGY     /     CONSULTORIA')
        if demo:
            c.drawRightString(551,803,'DEMO  /  DADOS FICTÍCIOS')
        c.setFont('Helvetica',9)
        c.drawString(44,32,'Registro '+record['id']+'   /   Versão '+record['version'])
        c.drawRightString(551,32,'Página '+str(doc.page))
    story=[]
    def line(s,level=0):
        text=''.join(ch if ch.isprintable() or ch=='\n' else ' ' for ch in str(s))
        text=escape(text).replace('\n','<br/>')
        style=ParagraphStyle('line',fontName='Helvetica-Bold' if level else 'Helvetica',
                             fontSize=[10.5,10.5,15][level],leading=[14,14,19][level],
                             textColor=HexColor('#07594e' if level else '#183839'),
                             spaceBefore=7 if level else 0,spaceAfter=5,keepWithNext=int(bool(level)))
        story.append(Paragraph(text,style))
    ts=datetime.fromisoformat(record['accepted_at_utc']).astimezone(ZoneInfo('America/Sao_Paulo'))
    line('Ficha e aceite da sessão',2)
    line(ts.strftime('%d/%m/%Y às %H:%M:%S')+' (Brasília) • '+record['email'])
    line('Termo aceito e aviso de privacidade lido. Convite para retorno '+('autorizado.' if record['invite_return'] else 'não autorizado.'))
    line('Dados de telefone e faturamento omitidos nesta cópia.')
    if released:
        line('Plano liberado pelo consultor',2)
        line(released)
    for title,questions in meta['schema']:
        visible=[(label,record['fields'].get(k)) for k,label,*_ in questions
                 if k not in ('phone','revenue') and record['fields'].get(k)]
        if visible:
            line(title,2)
            for label,value in visible:
                line(label,1)
                line(value)
    line('Termo e condições aceitas',2)
    for part in meta['terms'].split('\n\n'):
        if part.strip():line(part)
    line('SHA-256 do termo • '+record['terms_sha256'])
    doc.build(story,onFirstPage=stamp,onLaterPages=stamp)
    return buf.getvalue()
