"""Regras locais de apoio à sessão. Saída exclusiva do consultor."""
from decimal import Decimal, ROUND_HALF_UP
import re
from unicodedata import normalize

DIMENSIONS = [
    'Digitalização de processos e documentos', 'Qualidade dos dados',
    'Integração entre sistemas', 'Automação de tarefas repetidas',
    'Capacitação da equipe', 'Abertura a mudanças tecnológicas',
    'Segurança da informação', 'Governança e responsáveis pelos dados',
    'Uso de IA na rotina', 'Capacidade de implementar mudanças'
]
AREAS = {
    'Atendimento': ('Triar as dúvidas mais comuns com um roteiro revisado', 'minutos por conversa e correções', 'prometer sem confirmar', 1),
    'Estoque / compras': ('Conferir consumo e saldo em uma lista antes da compra', 'faltas por semana', 'usar saldo desatualizado', 2),
    'Marketing / conteúdo': ('Testar um modelo de pauta e revisão editorial', 'minutos por peça aprovada', 'publicar informação incorreta', 1),
    'Comercial / vendas': ('Organizar um lembrete de retorno para propostas abertas', 'propostas sem retorno no prazo', 'fazer contatos indevidos', 1),
    'Financeiro': ('Conferir divergências em uma planilha de conciliação', 'pendências por lote', 'aceitar um lançamento incorreto', 2),
    'Operações': ('Revisar uma passagem de tarefa com lista de conferência', 'retrabalho por lote', 'omitir uma exceção', 1),
    'Outra': ('Mapear uma execução e retirar uma etapa redundante', 'minutos por execução', 'remover um controle necessário', 2)
}
SCORES = ['Não sei avaliar'] + list('012345')
CLOSING = 'Se só uma coisa melhorasse nos próximos 30 dias, qual pagaria a consultoria sozinha?'
NOTES = {
    'right':'O que o diagnóstico acertou?', 'wrong':'O que errou ou precisa ser corrigido?',
    'unclear':'Quais perguntas geraram dúvida?', 'objections':'Objeções literais sem identificação',
    'product':'Soluções candidatas a produto da Stein', 'owner':'Função responsável pelo teste',
    'next':'Próximo passo combinado', 'date':'Data da decisão', 'baseline':'Medida inicial, período e fonte',
    'target':'Meta acordada e unidade', 'actual':'Leitura no retorno, período e número de casos',
    'decision':'Decisão e motivo no retorno',
    'answer':'RESPONDER • O que acertou ou errou no teste do horário?',
    'ask':'PERGUNTAR • O que acertou ou errou no teste do bairro?',
    'handoff':'ENCAMINHAR • O que acertou ou errou no teste de desconto?'
}

def questionnaire(base, kind):
    company, people, flow, goal = [list(q) for _,q in base]
    if kind == 'short':
        return [
            ['Atendimento • cerca de 5 minutos', [
                company[0], company[2], company[5], people[0],
                ['tools','Quais canais e recursos usa no UaizyChat?', 'textarea',True],
                ['volume','Quantas pessoas atendem e quantas conversas recebem por dia?', 'text',True],
                ['wait','Quanto o cliente espera pela primeira resposta?', 'text',False],
                ['claude','Como usa o Claude hoje?',flow[2][2],True],goal[0]]],
            ['Exemplo fictício e decisão', [
                flow[3],['case','Escreva uma pergunta fictícia que se repete e a resposta ideal.', 'textarea',True],
                flow[5],people[2], people[3], people[4], goal[1],goal[2],goal[3],goal[4]]]
        ]
    if kind != 'full':
        return base
    task_fields = []
    for n in range(1,4):
        for key,label,t in [
            ('task','Tarefa','text'),('area','Área',list(AREAS)),
            ('hours','Horas da equipe por semana, somadas uma única vez','decimal'),
            ('who','Função responsável','text'),('freq','Frequência','text'),
            ('redo','Retrabalho',['Nunca','Às vezes','Com frequência','Não sei'])]:
            task_fields.append([key+str(n),f'{n} · {label}',t,n==1 and key=='task'])
    task_fields += [
        ['rate','Custo médio por hora em R$ para essas tarefas, se conhecido','decimal',False],
        ['critical','Existe risco crítico atual que exige parar a atividade?',['Não','Sim','Não sei'],False],
        ['incident','Se sim, descreva o evento e o efeito observado, sem identificar pessoas.','textarea',False]]
    maturity = [[f'm{n}',label,SCORES,False] for n,label in enumerate(DIMENSIONS)]
    return base[:3]+[['Se você pudesse eliminar três tarefas da sua empresa que consomem tempo e dinheiro todos os dias, quais seriam?',task_fields],
                     ['Maturidade autodeclarada',maturity],base[3]]

def number(value, maximum):
    if not value.strip():
        return None
    if not re.fullmatch(r'[0-9]{1,8}([.,][0-9]{1,2})?',value):
        raise ValueError('Use um número positivo ou zero, com até duas casas decimais.')
    x=Decimal(value.replace(',','.'))
    if x>maximum:
        raise ValueError(f'Valor acima do limite de {maximum}.')
    return x

def validate(fields):
    number(fields.get('rate',''), 99999999)
    for n in '123':
        number(fields.get('hours'+n,''), 99999999)
        if not fields.get('task'+n) and any(fields.get(k+n) for k in ('area','hours','who','freq','redo')):
            raise ValueError('Dê um nome à tarefa '+n+' ou limpe seus detalhes.')

def vague(s):
    t=normalize('NFKD',s or '').encode('ascii','ignore').decode().lower().strip(' .!?')
    return len(t)<4 or t in ('nao sei','nenhum','nao informado','talvez','depende','sim','nao') or t.endswith((' e',' de',' ou',' para'))

def br(num,places=1):
    rounded=num.quantize(Decimal(1).scaleb(-places),ROUND_HALF_UP)
    return f'{rounded:,.{places}f}'.translate(str.maketrans(',.','.,'))

def diagnose(f,kind):
    gaps=[]
    for key,question in [
        ('pain','Na última ocorrência, o que travou e qual foi a consequência?'),
        ('limits','Que limite de tempo, orçamento ou uso de dados precisa ser respeitado?'),
        ('base','Qual é a medida de hoje, em que período, e a meta para 30 dias?'),
        ('rules','Qual fonte vale como referência e quem aprova exceções?'),
        ('owner','Quem tem disponibilidade para executar e medir o teste?'),
        ('expectation','O que precisa conseguir fazer sozinho no fim da sessão?')]:
        if vague(f.get(key)):
            gaps.append(question)
    rate=number(f.get('rate',''),99999999)
    ranking=[]
    opportunities=[]
    for n in '123':
        task=f.get('task'+n)
        if not task:
            continue
        hours=number(f.get('hours'+n,''),99999999)
        area=f.get('area'+n)
        redo=f.get('redo'+n)
        freq=f.get('freq'+n)
        who=f.get('who'+n)
        monthly=hours*Decimal('4.33') if hours is not None else None
        missing=[name for name,value in [('área',area),('horas semanais',hours),('função',who),('frequência',freq),('retrabalho',redo)] if value in (None,'','Não sei')]
        if missing:
            gaps.append(f'Tarefa {n} • Pode detalhar '+', '.join(missing)+'?')
        if vague(task):
            gaps.append(f'Tarefa {n} • Pode mostrar um exemplo fictício de entrada e saída?')
        ranking.append((hours,dict(task=task,area=area,who=who,freq=freq,redo=redo,
                     week=br(hours,2) if hours is not None else None,
                     month=br(monthly) if monthly is not None else None,
                     cost=br(monthly*rate,2) if rate is not None and monthly is not None else None)))
        solution,kpi,risk,effort=AREAS.get(area,AREAS['Outra'])
        # Heurística de triagem, não estimativa de retorno financeiro.
        impact=3 if redo=='Com frequência' or (hours is not None and hours>=8) else (
            2 if redo=='Às vezes' or (hours is not None and hours>=3) else 1)
        low=hours is None or not area or vague(task)
        priority='P3' if low or impact==1 else ('P1' if effort==1 else 'P2')
        evidence=f'{task} • '+(br(hours,2)+' h/semana' if hours is not None else 'tempo desconhecido')+' • retrabalho '+(redo or 'não informado')
        opportunities.append(dict(problem=task,evidence=evidence,solution=solution,
            effort=['','Baixo','Médio'][effort],impact=['','Baixo','Médio','Alto'][impact],
            risk=risk,indicator=kpi,confidence='Baixa' if missing or low else 'Média, por autodeclaração',
            priority=priority,weight=impact/effort if not low else 0,
            reason='Ainda faltam dados essenciais.' if low else 'Impacto pelo tempo semanal e retrabalho, dividido pelo esforço relativo.'))
    if f.get('critical')=='Sim':
        if vague(f.get('incident')):
            gaps.insert(0,'Há relato de risco crítico. O que ocorreu? Suspender ampliação até esclarecer.')
        else:
            opportunities.append(dict(problem='Risco crítico relatado • confirmar imediatamente',
                evidence=f['incident'],solution='Conter o evento, retomar a rotina segura e verificar com o responsável.',
                effort='A avaliar',impact='Alto',risk='continuar com a atividade afetada',indicator='incidentes ativos',
                confidence='A confirmar',priority='P0',weight=100,reason='Risco crítico explicitamente relatado com descrição.'))
    if not ranking:
        opportunities.append(dict(problem=f.get('pain') or 'Entender o atendimento',
            evidence=f.get('case') or f.get('expectation') or 'Coletar um exemplo',
            solution='Comparar roteiro manual e rascunho revisado em três exemplos fictícios.',
            effort='Baixo',impact='A avaliar',risk='prometer uma condição sem aprovação',
            indicator='minutos por atendimento e taxa de correções',confidence='Baixa',
            priority='P3' if gaps else 'P1',weight=1,reason='Hipótese para validação na sessão, sem estimativa de horas.'))
    ranking.sort(key=lambda row: row[0] if row[0] is not None else -1,reverse=True)
    opportunities.sort(key=lambda x:-x['weight'])
    known=[h for h,_ in ranking if h is not None]
    total=sum(known)*Decimal('4.33') if known else None
    scores={label:int(f['m'+str(i)]) if f.get('m'+str(i)) in SCORES[1:] else None for i,label in enumerate(DIMENSIONS)}
    values=[x for x in scores.values() if x is not None]
    if kind=='full':
        if rate is None:gaps.append('Há um custo por hora documentado que se aplique a todas as tarefas?')
        if len(values)<10:gaps.append('Que evidência existe para as dimensões não avaliadas?')
    pilot=opportunities[0].copy()
    if pilot['priority']!='P0' and (not pilot['weight'] or f.get('critical')=='Sim'):
        pilot['solution']='Observar a rotina sem alterar a operação e esclarecer riscos e dados ausentes.'
    pilot['success']=('Responsável confirma contenção e nenhum incidente ativo.' if pilot['priority']=='P0'
                      else 'Cumprir a meta combinada para '+pilot['indicator']+' sem piorar a qualidade ou falhar no repasse humano.')
    pilot['stop']='Interromper e retornar ao fluxo manual seguro se houver exposição de dados, promessa indevida, erro crítico ou falha de repasse.'
    objections=['Hipótese • a equipe tem tempo para revisar e medir os casos?']
    if f.get('decision')!='Eu decido':objections.append('Hipótese • será necessária aprovação de outro decisor?')
    if not vague(f.get('limits')):objections.append('Como respeitar a restrição relatada? '+f['limits'])
    plan='\n'.join([
        'Prioridade • '+pilot['problem'],
        'Teste proposto • '+pilot['solution'],
        'Responsável • '+(f.get('owner') or 'confirmar na reunião'),
        'Medida • '+pilot['indicator']+'. Referência declarada • '+(f.get('base') or 'medir na primeira semana'),
        'Dias 1 a 7 • Medir '+pilot['indicator']+'. Validar o volume, a fonte e a meta com o responsável.',
        'Dias 8 a 14 • Ensaiar com casos fictícios e registrar os erros com revisão humana.',
        'Dias 15 a 21 • Ajustar e repetir as exceções. Verificar o risco de '+pilot['risk']+'.',
        'Dias 22 a 30 • Comparar períodos equivalentes e decidir se mantém, ajusta ou encerra.',
        'Sucesso proposto • '+pilot['success'],pilot['stop']])
    if f.get('critical')=='Sim':
        plan='Suspender a expansão e confirmar contenção com a pessoa responsável antes de qualquer teste.\n'+plan
    return dict(summary=f.get('expectation') or 'Confirmar objetivo',goal=f.get('goal'),ranking=[r for _,r in ranking],
        hours=br(total) if total is not None else None,partial=len(known)!=len(ranking),
        rate=br(rate,2) if rate is not None else None,cost=br(total*rate,0) if total is not None and rate is not None else None,
        maturity=br(Decimal(sum(values))/len(values)) if values else None,scores=scores if kind=='full' else {},
        evaluated=len(values),opportunities=opportunities,top=opportunities[:3],pilot=pilot,
        gaps=gaps,objections=objections,closing=CLOSING,plan=plan,
        defer='Adiar integração e envio automático até verificar a fonte, permissões, volume e taxa de erros. Testar a alternativa sem IA primeiro.')
