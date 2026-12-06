from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from catalogo import PRODUCTS, DATA_REQUESTS, MEETINGS, PREP, CLOSE, POST, INTERFACES
from storage import tasks_progress

def safe(v):
    if isinstance(v,(dict,list)): v='; '.join(str(x) for x in v) if isinstance(v,list) else str(v)
    if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): v="'"+v
    return v

def workbook(state):
    wb=Workbook(); wb.remove(wb.active)
    def sheet(title,headers,rows):
        s=wb.create_sheet(title); s.append(headers)
        for r in rows: s.append([safe(v) for v in r])
        for c in s[1]: c.fill=PatternFill('solid',fgColor='183249'); c.font=Font(color='FFFFFF',bold=True); c.alignment=Alignment(wrap_text=True)
        s.freeze_panes='A2'; s.auto_filter.ref=s.dimensions
        for i,h in enumerate(headers,1): s.column_dimensions[get_column_letter(i)].width=min(65,max(15,len(h)+3, max((min(len(str(s.cell(r,i).value or '')),55) for r in range(2,min(s.max_row,100)+1)),default=0)))
        for row in s.iter_rows(min_row=2):
            for c in row: c.alignment=Alignment(vertical='top',wrap_text=True)
    rows=[]; check=[]
    for p in PRODUCTS:
        for t in p['tasks']:
            r=state['tasks'].get(t['id'],{}); rows.append([p['id'],t['id'],t['title'],r.get('status','Não iniciado'),t['method'],t['output'],r.get('notes',''),r.get('evidence',''),r.get('due',''),r.get('updated','')])
            for i,c in enumerate(t['checks']): check.append([t['id'],c,'Sim' if i in r.get('checks',[]) else 'Não'])
    sheet('Produtos',['Produto','Descrição','Horas previstas','Horas registradas','Honorários propostos','Concluídas','Aplicáveis','Não aplicáveis','Progresso','Marco sugerido','Validação','Protocolo'],[[p['id'],p['title'],p['hours'],sum(h['hours'] for h in state['hours'] if h['product']==p['id']),p['value'],*tasks_progress(state,p['id'])[:3],round(tasks_progress(state,p['id'])[3]*100,1),p['months'],state['products'].get(p['id'],{}).get('status','Não enviado'),state['products'].get(p['id'],{}).get('protocol','')] for p in PRODUCTS])
    sheet('Atividades',['Produto','ID','Atividade','Status','Método','Saída','Notas','Evidência','Prazo','Atualização'],rows)
    sheet('Checklist técnico',['Atividade','Item','Marcado'],check)
    sheet('Matriz de dados',['ID','Informação','Fonte sugerida','Prioridade','Formato','Status','Responsável','Contato','Prazo','Ano-base','Cobertura','Qualidade','Local do arquivo','Lacuna/alternativa/impacto'],[[id,t,f,p,fmt,*[state['data'].get(id,{}).get(k,'Não solicitado' if k=='status' else '') for k in ['status','owner','contact','due','year','coverage','quality','file','notes']]] for id,t,f,p,fmt in DATA_REQUESTS])
    allm=MEETINGS+state['extra_meetings']; mrows=[]; mchecks=[]
    for m in allm:
        r=state['meetings'].get(m['id'],{}); mrows.append([m.get('visit','V01'),m['date'],m['time'],m['title'],m['owner'],r.get('status','Planejado'),m['objective'],r.get('participants',''),r.get('notes',''),r.get('received',''),r.get('pending',''),r.get('next',''),m['warning']])
        for j,b in enumerate(m['blocks']):
            for i,c in enumerate(b['items']): mchecks.append([m['id'],b['title'],c,'Sim' if f'{j}:{i}' in r.get('checks',[]) else 'Não'])
    sheet('Reuniões',['Visita','Data','Horário','Compromisso','Responsável agenda','Status','Objetivo','Participantes','Ata','Recebidos','Pendências','Próximos passos','Alerta'],mrows)
    sheet('Pautas',['Reunião','Bloco','Item','Abordado'],mchecks)
    sheet('Visitas',['ID','Título','Início','Fim','Objetivo','Notas'],[['V01','1ª visita técnica','2026-12-07','2026-12-10','Leitura territorial e mobilização',state['visits'].get('V01',{}).get('notes','')]]+[[v['id'],v['title'],v['start'],v['end'],v['objective'],state['visits'].get(v['id'],{}).get('notes','')] for v in state['extra_visits']])
    vr=state['visits'].get('V01',{}); sheet('Checklist visita 01',['Etapa','Item','Marcado'],[[kind,c,'Sim' if i in vr.get(key,[]) else 'Não'] for kind,key,items in [('Preparação','prep',PREP),('Resultados','close',CLOSE),('Pós-visita','post',[f'{a}: {b}' for a,b in POST])] for i,c in enumerate(items)])
    for title,key,cols in [('Horas','hours',['date','product','hours','description']),('Campo','field',['date','visit','meeting','local','coords','kind','observation','hypothesis','source','photo','project']),('Encaminhamentos','actions',['visit','meeting','description','owner','due','status','notes']),('Projetos','projects',['name','corridor','owner','stage','cost','source','notes'])]:
        sheet(title,cols,[[r.get(c,'') for c in cols] for r in state[key]])
    b=BytesIO(); wb.save(b); return b.getvalue()

def product_report(state,p):
    done,total,na,ratio=tasks_progress(state,p['id']); lines=[f'# {p["id"]} — {p["title"]}',f'Progresso: {done}/{total} aplicáveis ({ratio:.0%}); {na} não aplicáveis.',f'Horas registradas: {sum(h["hours"] for h in state["hours"] if h["product"]==p["id"]):.2f} / {p["hours"]}',f'Marco sugerido: {p["months"]}',f'Objetivo: {p["objective"]}','']
    for t in p['tasks']:
        r=state['tasks'].get(t['id'],{}); lines += [f'## {t["id"]} — {t["title"]}',f'Status: {r.get("status","Não iniciado")}',f'Método: {t["method"]}',f'Saída: {t["output"]}']+[f'- [{"x" if i in r.get("checks",[]) else " "}] {c}' for i,c in enumerate(t['checks'])]+[f'Notas: {r.get("notes","")}',f'Evidência: {r.get("evidence","")}',f'Prazo: {r.get("due","")}', '']
    lines += ['## Validação',str(state['products'].get(p['id'],{})),'','Registro gerencial; não substitui a entrega técnica.']; return '\n'.join(lines)

def visit_report(state,visit,meetings):
    lines=[f'# {visit["title"]}',f'{visit["start"]} a {visit["end"]}',visit['objective'],'']
    for m in meetings:
        r=state['meetings'].get(m['id'],{}); lines += [f'## {m["date"]} · {m["time"]} · {m["title"]}',f'Papel: {m["role"]} | Responsável: {m["owner"]}',f'Local: {m["where"]}',f'Status: {r.get("status","Planejado")}',f'Objetivo: {m["objective"]}',f'Alerta: {m["warning"]}',f'Fala sugerida: {m["opening"]}','### Agenda']+[f'- {a}' for a in m['agenda']]
        for j,b in enumerate(m['blocks']): lines += [f'### {b["title"]}']+[f'- [{"x" if f"{j}:{i}" in r.get("checks",[]) else " "}] {c}' for i,c in enumerate(b['items'])]
        lines += ['### Solicitações']+[f'- {id}: {next((d[1] for d in DATA_REQUESTS if d[0]==id),id)}' for id in m['requests']]+[f'Resultado esperado: {m["result"]}',f'Participantes: {r.get("participants","")}',f'Ata: {r.get("notes","")}',f'Recebidos: {r.get("received","")}',f'Pendências: {r.get("pending","")}',f'Próximos passos: {r.get("next","")}', '']
    vr=state['visits'].get(visit['id'],{})
    if visit['id']=='V01':
        for title,body in INTERFACES: lines += ['## '+title,body]
    groups=[('Preparação','prep',PREP),('Resultados mínimos','close',CLOSE)]
    if visit['id']=='V01': groups.append(('Pós-visita — datas sugeridas','post',[f'{a}: {b}' for a,b in POST]))
    for title,key,items in groups:
        lines += ['## '+title]+[f'- [{"x" if i in vr.get(key,[]) else " "}] {item}' for i,item in enumerate(items)]
    lines += ['## Observações da visita',vr.get('notes','')]
    for r in state['field']:
        if r.get('visit')==visit['id']: lines += [f'- Campo: {r.get("local")} | {r.get("coords")} | {r.get("observation")} | Hipótese: {r.get("hypothesis")} | Foto: {r.get("photo")}']
    for r in state['actions']:
        if r.get('visit')==visit['id']: lines += [f'- Encaminhamento: {r.get("description")} | {r.get("owner")} | {r.get("due")} | {r.get("status")}']
    return '\n'.join(lines)

def printable(markdown):
    """Self-contained offline HTML, with escaped user-entered text."""
    from html import escape
    body=[]
    for line in markdown.splitlines():
        if line.startswith('# '): body.append('<h1>'+escape(line[2:])+'</h1>')
        elif line.startswith('## '): body.append('<h2>'+escape(line[3:])+'</h2>')
        elif line.startswith('### '): body.append('<h3>'+escape(line[4:])+'</h3>')
        elif line.startswith('- [x] '): body.append('<p class="item done">☑ '+escape(line[6:])+'</p>')
        elif line.startswith('- [ ] '): body.append('<p class="item">☐ '+escape(line[6:])+'</p>')
        elif line.startswith('- '): body.append('<p class="item">• '+escape(line[2:])+'</p>')
        elif line: body.append('<p>'+escape(line)+'</p>')
    return '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rio do Sul 2050 | Roteiro</title><style>body{font:16px/1.5 system-ui,sans-serif;color:#183249;max-width:850px;margin:28px auto;padding:0 18px}h1{border-bottom:3px solid #176B72;padding-bottom:12px}h2{border-top:1px solid #ccd8dd;padding-top:18px}h3{color:#176B72}p{margin:8px 0;white-space:pre-wrap;overflow-wrap:anywhere}.item{padding-left:18px}.done{color:#176B72}@media print{body{font-size:11pt;margin:0;max-width:none}h1,h2,h3{break-after:avoid}p{orphans:2;widows:2}}</style><body><p><small>RIO DO SUL 2050 · Engenharia de Transportes · Registro gerencial</small></p>'+''.join(body)+'</body></html>'
