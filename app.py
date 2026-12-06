import hmac, uuid
from datetime import date
import pandas as pd
import streamlit as st
from catalogo import PRODUCTS, DATA_REQUESTS, MEETINGS, PREP, CLOSE, POST, WARNINGS, INTERFACES
from storage import fresh, now, dumps, loads, tasks_progress, TASK_STATUS, DATA_STATUS, MEETING_STATUS, github_load, github_save
from exportacao import workbook, product_report, visit_report, printable

st.set_page_config(page_title='Rio do Sul 2050 | Transportes',page_icon='🛣️',layout='wide')

def secret(name,default=None):
    try: return st.secrets.get(name,default)
    except Exception: return default

password=str(secret('app_password',''))
github=secret('github')
if github and not password:
    st.error('Configure app_password nos Secrets antes de habilitar persistência remota.'); st.stop()
if password and not st.session_state.get('authenticated'):
    st.title('Rio do Sul 2050 | Acesso restrito')
    with st.form('login'):
        entered=st.text_input('Senha de acesso',type='password')
        if st.form_submit_button('Entrar'):
            if hmac.compare_digest(entered.encode(),password.encode()): st.session_state.authenticated=True; st.rerun()
            else: st.error('Senha incorreta.')
    st.stop()
if 'state' not in st.session_state:
    st.session_state.state=fresh(); st.session_state.dirty=False; st.session_state.remote_loaded=False; st.session_state.remote_sha=None; st.session_state.rev=0
    if github:
        try:
            loaded,sha=github_load(github)
            if loaded: st.session_state.state=loaded
            st.session_state.remote_sha=sha; st.session_state.remote_loaded=True
        except Exception as e: st.session_state.init_error=str(e)
s=st.session_state.state

def change():
    s['updated_at']=now(); st.session_state.dirty=True

def update(group,id,value):
    s[group][id]=value; change()

def key(n): return f'{st.session_state.rev}_{n}'
def idx(seq,value): return seq.index(value) if value in seq else 0
def df(rows):
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info('Nenhum registro ainda.')
def uid(prefix): return prefix+'-'+uuid.uuid4().hex[:10]
def add(group,record): s[group].append({'id':uid(group),**record}); change()
def stamp(): return date.today().isoformat()
def download_backup(): st.download_button('Baixar backup completo (JSON)',dumps(s),f'rio_do_sul_2050_{stamp()}.backup.json','application/json',key='backupdl',use_container_width=True)
def save_message(): st.success('Registro atualizado na sessão. Salve no repositório privado ou baixe o backup.')
def reset_widgets(): st.session_state.rev+=1

st.sidebar.title('RIO DO SUL 2050')
st.sidebar.caption('Engenharia de Transportes · v1.0.0')
section=st.sidebar.radio('Navegação',['A · Desenvolvimento do trabalho','B · Visitas técnicas'],key='section')
st.sidebar.divider()
if st.session_state.get('init_error'): st.sidebar.warning('Falha no carregamento remoto inicial. Use backup ou tente recarregar. '+st.session_state.init_error)
if github:
    st.sidebar.caption('Armazenamento: GitHub privado (opcional)')
    if st.session_state.remote_loaded: st.sidebar.caption('Versão remota identificada.')
    if st.sidebar.button('Salvar progresso no GitHub',disabled=not st.session_state.remote_loaded,use_container_width=True):
        try:
            st.session_state.remote_sha=github_save(github,s,st.session_state.remote_sha); st.session_state.dirty=False; st.sidebar.success('Progresso salvo no repositório privado.')
        except Exception as e: st.sidebar.error(str(e))
    with st.sidebar.expander('Recarregar dados remotos'):
        confirm=st.checkbox('Confirmo que posso substituir a sessão atual',key='remoteconfirm')
        if st.button('Recarregar',disabled=not confirm):
            try:
                loaded,sha=github_load(github); st.session_state.state=loaded or fresh(); st.session_state.remote_sha=sha; st.session_state.remote_loaded=True; st.session_state.dirty=False; st.session_state.pop('init_error',None); reset_widgets(); st.rerun()
            except Exception as e: st.error(str(e))
else: st.sidebar.warning('Modo sessão: não há armazenamento permanente. Baixe o JSON após registrar alterações.')
if st.session_state.dirty: st.sidebar.warning('Alterações na sessão. Salve/baixe antes de sair.')
with st.sidebar:
    download_backup()
    st.download_button('Exportar acompanhamento (Excel)',workbook(s),f'Rio_do_Sul_2050_{stamp()}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True,key='excelall')
    with st.expander('Restaurar backup JSON'):
        uploaded=st.file_uploader('Arquivo de backup',type=['json'],key='restorefile')
        confirm=st.checkbox('Confirmo a substituição dos registros atuais',key='restoreconfirm')
        if st.button('Restaurar',disabled=not(uploaded and confirm)):
            try:
                st.session_state.state=loads(uploaded.getvalue()); st.session_state.dirty=True; reset_widgets(); st.rerun()
            except Exception as e: st.error(f'Não restaurado: {e}')
    if password and st.button('Sair e limpar sessão'):
        st.session_state.clear(); st.rerun()
    st.caption('Não armazene dados pessoais sensíveis, credenciais ou documentos sigilosos. Use referências em repositório institucional autorizado.')

st.title('Programa Rio do Sul 2050')
st.caption('Consultoria sênior · Mobilidade urbana, transportes e logística')

# Shared tools

def data_panel(filter_ids=None, prefix='all'):
    data=[d for d in DATA_REQUESTS if filter_ids is None or d[0] in filter_ids]
    if not data: st.info('Nenhuma solicitação pré-vinculada.'); return
    options={d[0]:d for d in data}
    rows=[{'ID':i,'Informação':t,'Fonte':f,'Prioridade':p,'Status':s['data'].get(i,{}).get('status','Não solicitado'),'Responsável':s['data'].get(i,{}).get('owner',''),'Prazo':s['data'].get(i,{}).get('due','')} for i,t,f,p,fmt in data]
    if filter_ids is None:
        c1,c2=st.columns(2); priority=c1.selectbox('Prioridade',['Todas','P0','P1','P2'],key=key(prefix+'priority')); status=c2.selectbox('Situação',['Todas']+DATA_STATUS,key=key(prefix+'filter'))
        rows=[r for r in rows if (priority=='Todas' or r['Prioridade']==priority) and (status=='Todas' or r['Status']==status)]
    df(rows)
    i=st.selectbox('Selecionar informação para registrar',list(options),format_func=lambda i:f'{i} · {options[i][1]}',key=key(prefix+'dataid'))
    _,title,source,priority,fmt=options[i]; r=s['data'].get(i,{})
    st.caption(f'Fonte sugerida: {source} | Prioridade: {priority} | Formato: {fmt}')
    with st.form(key(prefix+'dataform'+i)):
        status=st.selectbox('Situação',DATA_STATUS,index=idx(DATA_STATUS,r.get('status')))
        c1,c2=st.columns(2); owner=c1.text_input('Responsável',r.get('owner','')); contact=c2.text_input('Ponto focal institucional',r.get('contact',''))
        c1,c2=st.columns(2); due=c1.text_input('Prazo acordado',r.get('due',''),placeholder='AAAA-MM-DD ou a confirmar'); year=c2.text_input('Ano-base / período',r.get('year',''))
        c1,c2=st.columns(2); coverage=c1.text_input('Cobertura / unidade',r.get('coverage','')); quality=c2.text_input('Qualidade / consistência',r.get('quality',''))
        file=st.text_input('Referência do arquivo no repositório autorizado',r.get('file','')); notes=st.text_area('Lacuna, tentativa de obtenção, alternativa e impacto',r.get('notes',''))
        if st.form_submit_button('Registrar informação'):
            update('data',i,dict(status=status,owner=owner,contact=contact,due=due,year=year,coverage=coverage,quality=quality,file=file,notes=notes,updated=now())); st.rerun()

def hours_panel():
    st.subheader('Controle de dedicação')
    h=sum(x['hours'] for x in s['hours']); c1,c2,c3=st.columns(3); c1.metric('Horas previstas','250 h'); c2.metric('Registradas',f'{h:.2f} h'); c3.metric('Saldo indicativo',f'{250-h:.2f} h')
    if h>250: st.warning('Limite proposto superado. Validar ajuste formal de escopo.')
    df([{'Produto':p['id'],'Previstas':p['hours'],'Registradas':sum(x['hours'] for x in s['hours'] if x['product']==p['id']),'Saldo':p['hours']-sum(x['hours'] for x in s['hours'] if x['product']==p['id'])} for p in PRODUCTS])
    with st.form(key('hoursadd')):
        c1,c2,c3=st.columns(3); d=c1.date_input('Data'); product=c2.selectbox('Produto',[p['id'] for p in PRODUCTS]); hours=c3.number_input('Horas técnicas',min_value=0.25,max_value=24.0,value=1.0,step=.25)
        description=st.text_input('Atividade (inclui preparação, reuniões e consolidação; exclui deslocamento)')
        if st.form_submit_button('Registrar horas'):
            if not description.strip(): st.error('Descreva a atividade.')
            else: add('hours',dict(date=str(d),product=product,hours=hours,description=description)); st.rerun()
    df(s['hours']); remove_record('hours','hora')

def remove_record(group,label,visit_id=None):
    records=[r for r in s[group] if visit_id is None or r.get('visit')==visit_id]
    if not records: return
    with st.expander(f'Corrigir / excluir registro de {label}'):
        ids=[r['id'] for r in records if 'id' in r]
        if not ids: return
        item=st.selectbox('Registro',ids,format_func=lambda i:next((f'{r.get("date",r.get("due",""))} · {r.get("description",r.get("local",r.get("name",i)))}' for r in s[group] if r.get('id')==i),i),key=key('del'+group))
        ok=st.checkbox('Confirmo a exclusão',key=key('delok'+group))
        if st.button('Excluir registro',disabled=not ok,key=key('delbtn'+group)):
            s[group]=[r for r in s[group] if r.get('id')!=item]; change(); reset_widgets(); st.rerun()

def projects_panel():
    st.subheader('Inventário de estudos, projetos e intervenções')
    with st.form(key('projectadd')):
        name=st.text_input('Nome do projeto / estudo'); c1,c2=st.columns(2); corridor=c1.text_input('Corredor / local'); owner=c2.text_input('Órgão competente'); c1,c2=st.columns(2); stage=c1.selectbox('Maturidade',['A confirmar','Ideia','Estudo','Projeto preliminar','Projeto básico','Projeto executivo','Contratado','Em execução','Concluído']); cost=c2.text_input('Custo indicativo / data-base'); source=st.text_input('Fonte / referência documental'); notes=st.text_area('Condicionantes, financiamento e próximos passos')
        if st.form_submit_button('Incluir projeto'):
            if not name.strip(): st.error('Informe o nome.')
            else: add('projects',dict(name=name,corridor=corridor,owner=owner,stage=stage,cost=cost,source=source,notes=notes)); st.rerun()
    df(s['projects']); remove_record('projects','projeto')

if section.startswith('A'):
    st.header('A · Desenvolvimento do trabalho')
    tab=st.radio('Área de trabalho',['Visão geral','Produtos D1–D6','Matriz de dados','Inventário de projetos','Controle de horas','Referências e escopo'],horizontal=True,key='a_tab')
    if tab=='Visão geral':
        done,total,na,ratio=tasks_progress(s); h=sum(r['hours'] for r in s['hours']); c1,c2,c3,c4=st.columns(4); c1.metric('Avanço físico',f'{ratio:.0%}'); c2.metric('Atividades concluídas',f'{done}/{total}'); c3.metric('Horas registradas',f'{h:.1f}/250'); c4.metric('Honorários propostos','R$ 100 mil')
        st.progress(ratio); st.caption(f'{na} não aplicáveis, excluídas do denominador. Avanço por atividades, não por horas nem aprovação contratual.')
        for p in PRODUCTS:
            d,t,n,r=tasks_progress(s,p['id']); a,b=st.columns([3,1]); a.markdown(f'**{p["id"]} · {p["title"]}**'); b.write(f'{d}/{t} · {r:.0%}'); st.progress(r); st.caption(f'{p["months"]} (sugerido) · {p["hours"]} h · R$ {p["value"]:,.0f}'.replace(',','.'))
        st.subheader('Próximas atividades / bloqueios')
        pending=[{'Produto':p['id'],'Atividade':t['id']+' '+t['title'],'Situação':s['tasks'].get(t['id'],{}).get('status','Não iniciado'),'Prazo':s['tasks'].get(t['id'],{}).get('due','')} for p in PRODUCTS for t in p['tasks'] if s['tasks'].get(t['id'],{}).get('status','Não iniciado') not in ('Concluído','Não aplicável')]; pending.sort(key=lambda r: (r['Situação']!='Bloqueado',r['Situação']!='Em andamento')); df(pending)
        st.subheader('Prazos globais do Programa (relativos à Ordem de Início)'); st.write('Mês 6: leitura técnica/comunitária e divisão territorial · mês 7: diagnóstico/prognóstico · mês 9: visão e diretrizes · mês 10: eixos e Programas 1–3 · mês 12: Masterplan consolidado. Marcos individuais sugeridos: D1 M3, D2 M5, D3 M6, D4 M8, D5 M9, D6 M11.')
        for w in WARNINGS: st.warning(w)
    elif tab=='Produtos D1–D6':
        p=st.selectbox('Produto',PRODUCTS,format_func=lambda p:p['id']+' — '+p['title'],key='productchoice'); st.subheader(p['title']); st.write(p['objective']); st.caption(p['source']+' · '+p['months']+' (sugestão)')
        d,t,n,r=tasks_progress(s,p['id']); c1,c2,c3=st.columns(3); c1.metric('Progresso',f'{r:.0%}'); c2.metric('Dedicação prevista',f'{p["hours"]} h'); c3.metric('Parcela proposta',f'R$ {p["value"]:,.0f}'.replace(',','.')); st.progress(r)
        st.download_button('Baixar roteiro e progresso deste produto (HTML para leitura/impressão)',printable(product_report(s,p)),f'{p["id"]}_roteiro_e_progresso.html','text/html',key='productdl'+p['id'])
        for t in p['tasks']:
            r=s['tasks'].get(t['id'],{}); status=r.get('status','Não iniciado')
            with st.expander(f'{t["id"]} · {t["title"]} — {status}',expanded=status in ('Em andamento','Bloqueado')):
                st.markdown('**Como fazer**'); st.write(t['method']); st.markdown('**Resultado esperado**'); st.write(t['output'])
                with st.form(key(t['id'])):
                    st.caption('Marque cada item após verificá-lo; se não se aplicar, justifique nas notas antes de marcar como verificado.')
                    checks=[i for i,c in enumerate(t['checks']) if st.checkbox(c,value=i in r.get('checks',[]),key=key(t['id']+'c'+str(i)))]
                    status=st.selectbox('Situação',TASK_STATUS,index=idx(TASK_STATUS,status)); due=st.text_input('Prazo interno',r.get('due','')); notes=st.text_area('Notas, decisões ou impedimentos',r.get('notes','')); evidence=st.text_input('Evidência / referência do arquivo',r.get('evidence',''))
                    if st.form_submit_button('Salvar atividade'):
                        if status=='Concluído' and len(checks)!=len(t['checks']): st.error('Verifique todos os itens para concluir; justifique nas notas os itens que não se aplicarem.')
                        elif status in ('Não aplicável','Bloqueado') and not notes.strip(): st.error('Informe a justificativa ou impedimento.')
                        else: update('tasks',t['id'],dict(status=status,checks=checks,notes=notes,evidence=evidence,due=due,updated=now())); st.rerun()
        st.subheader('Marco de entrega e validação')
        r=s['products'].get(p['id'],{}); statuses=['Não enviado','Enviado','Em revisão','Ajustes solicitados','Validado']
        with st.form(key('valid'+p['id'])):
            status=st.selectbox('Situação do produto',statuses,index=idx(statuses,r.get('status'))); protocol=st.text_input('Data, protocolo ou referência',r.get('protocol','')); comments=st.text_area('Comentários e rodadas de revisão',r.get('notes',''))
            if st.form_submit_button('Registrar marco'): update('products',p['id'],dict(status=status,protocol=protocol,notes=comments,updated=now())); st.rerun()
    elif tab=='Matriz de dados': st.subheader('Matriz compartilhada de solicitações'); st.caption('P0 indispensável · P1 importante · P2 complementar. A matriz inicial é sugerida; compatibilizar com o pedido oficial de 20/11.'); data_panel()
    elif tab=='Inventário de projetos': projects_panel()
    elif tab=='Controle de horas': hours_panel()
    else:
        st.subheader('Fontes, limites e decisões a confirmar')
        st.write('Plano de Trabalho Rio do Sul 2050, versão preliminar (setembro/2026), capítulos 5, 6, 7 e 10; Proposta Técnico-Comercial Revisada de 29/10/2026, seções 3–9; 1ª Visita Técnica — Rio do Sul — 7 a 9_12_2026.xlsx, abas Agenda, Pautas, Calendário e Disponibilidade. Documentos originais não incluídos no repositório.')
        for w in WARNINGS: st.warning(w)
        st.write('Entregáveis técnicos editáveis e até duas rodadas de comentários consolidados por produto. A FEPESE integra, revisa e protocola produtos globais. A aplicação é um instrumento gerencial e não substitui documentos técnicos, aprovação institucional nem o sistema oficial da FEPESE.')

else:
    st.header('B · Visitas técnicas')
    visits=[dict(id='V01',title='1ª visita técnica — Rio do Sul',start='2026-12-07',end='2026-12-10',objective='Leitura territorial, mobilização, levantamento de estudos e interfaces municipais.')]+s['extra_visits']
    visit=st.selectbox('Histórico de visitas',visits,format_func=lambda v:f'{v["title"]} · {v["start"]} a {v["end"]}',key='visitchoice'); vid=visit['id']
    with st.expander('Cadastrar nova visita técnica'):
        with st.form(key('newvisit')):
            title=st.text_input('Nome da visita'); c1,c2=st.columns(2); start=c1.date_input('Início'); end=c2.date_input('Fim'); obj=st.text_area('Objetivo')
            if st.form_submit_button('Criar visita'):
                if not title.strip() or end<start: st.error('Informe título e intervalo válido.')
                else: add('extra_visits',dict(title=title,start=str(start),end=str(end),objective=obj)); st.rerun()
    meetings=sorted(([m for m in MEETINGS] if vid=='V01' else [])+[m for m in s['extra_meetings'] if m['visit']==vid],key=lambda m:(m['date'],m['time']))
    st.write(visit['objective']); st.caption('Horários da agenda preliminar; confirmar com responsáveis. Registros são gerenciais, não substituem ata oficial.')
    tab=st.radio('Área da visita',['Agenda e roteiros','Preparação e fechamento','Registros de campo','Encaminhamentos'],horizontal=True,key='b_tab')
    st.download_button('Baixar roteiro e atas desta visita (HTML para leitura/impressão)',printable(visit_report(s,visit,meetings)),f'{vid}_roteiro_e_atas.html','text/html',key='visitdl'+vid)
    if tab=='Agenda e roteiros':
        with st.expander('Adicionar compromisso nesta visita'):
            with st.form(key('newmeeting'+vid)):
                d=st.date_input('Data',value=date.fromisoformat(visit['start'])); time=st.text_input('Horário',placeholder='09:00–10:00'); title=st.text_input('Compromisso'); c1,c2=st.columns(2); owner=c1.text_input('Responsável'); where=c2.text_input('Local'); role=st.text_input('Seu papel'); obj=st.text_area('Objetivo'); opening=st.text_area('Fala de abertura'); agenda=st.text_area('Agenda (um item por linha)'); items=st.text_area('Perguntas e checklist (um item por linha)'); requests=st.multiselect('Dados vinculados', [x[0] for x in DATA_REQUESTS]); result=st.text_area('Resultado esperado')
                if st.form_submit_button('Criar compromisso'):
                    if not title.strip() or not time.strip() or not visit['start']<=str(d)<=visit['end']: st.error('Informe título, horário e data dentro da visita.')
                    else: add('extra_meetings',dict(visit=vid,date=str(d),time=time,title=title,role=role,owner=owner,where=where,source='Cadastro manual',objective=obj,opening=opening,agenda=agenda.splitlines(),blocks=[{'title':'Pauta','items':[x for x in items.splitlines() if x.strip()]}],requests=requests,result=result,warning='')); st.rerun()
        if not meetings: st.info('Cadastre compromissos para esta visita.')
        else:
            df([{'Data':m['date'],'Horário':m['time'],'Compromisso':m['title'],'Responsável':m['owner'],'Situação':s['meetings'].get(m['id'],{}).get('status','Planejado')} for m in meetings])
            m=st.selectbox('Abrir roteiro',meetings,format_func=lambda m:f'{m["date"][8:10]}/{m["date"][5:7]} · {m["time"]} · {m["title"]}',key=key('meetingchoice'+vid)); mid=m['id']; r=s['meetings'].get(mid,{})
            st.subheader(m['title']); st.caption(f'{m["date"]} · {m["time"]} · {m["where"]} | Fonte: {m["source"]}'); st.write(f'**Seu papel:** {m["role"]} · **Responsável na agenda:** {m["owner"]}'); st.write(m['objective'])
            if m['warning']: st.warning(m['warning'])
            st.markdown('**Fala sugerida de abertura**'); st.info(m['opening']); st.markdown('**Sequência sugerida**'); st.markdown('\n'.join('- '+a for a in m['agenda'])); st.markdown('**Resultado esperado:** '+m['result'])
            total=sum(len(b['items']) for b in m['blocks']); checked=len(r.get('checks',[])); st.progress(min(checked/max(total,1),1.0)); st.caption(f'{checked}/{total} itens registrados como abordados')
            with st.form(key('meeting'+mid)):
                checks=[]
                for j,b in enumerate(m['blocks']):
                    st.markdown('**'+b['title']+'**')
                    for i,item in enumerate(b['items']):
                        code=f'{j}:{i}'
                        if st.checkbox(item,value=code in r.get('checks',[]),key=key(mid+code)): checks.append(code)
                status=st.selectbox('Situação do compromisso',MEETING_STATUS,index=idx(MEETING_STATUS,r.get('status'))); participants=st.text_area('Participantes e ponto focal',r.get('participants','')); notes=st.text_area('Ata / respostas / evidências',r.get('notes',''),height=180); received=st.text_area('Dados e projetos recebidos',r.get('received','')); pending=st.text_area('Pendências e lacunas',r.get('pending','')); nxt=st.text_area('Decisões e próximos passos',r.get('next',''))
                if st.form_submit_button('Salvar pauta e ata'):
                    update('meetings',mid,dict(status=status,checks=checks,participants=participants,notes=notes,received=received,pending=pending,next=nxt,updated=now())); st.rerun()
            st.subheader('Dados a solicitar / atualizar'); data_panel(m['requests'],prefix=mid)
        if vid=='V01':
            st.subheader('Interfaces paralelas')
            for title,body in INTERFACES: st.markdown('**'+title+'**'); st.write(body)
    elif tab=='Preparação e fechamento':
        r=s['visits'].get(vid,{})
        with st.form(key('prep'+vid)):
            groups=[('prep','Preparação',PREP),('close','Resultados mínimos',CLOSE),('post','Pós-visita — referências sugeridas',[f'{d} · {t}' for d,t in POST])] if vid=='V01' else [('prep','Preparação',PREP),('close','Resultados mínimos',CLOSE)]
            out={}
            for k,title,items in groups:
                st.subheader(title); out[k]=[i for i,c in enumerate(items) if st.checkbox(c,value=i in r.get(k,[]),key=key(vid+k+str(i)))]
            notes=st.text_area('Síntese e observações da visita',r.get('notes',''))
            if st.form_submit_button('Salvar preparação e fechamento'): update('visits',vid,dict(**out,notes=notes,updated=now())); st.rerun()
        if vid=='V01':
            for w in WARNINGS: st.warning(w)
    elif tab=='Registros de campo':
        st.subheader('Diário de campo')
        with st.form(key('field'+vid)):
            c1,c2=st.columns(2); d=c1.date_input('Data',value=date.fromisoformat(visit['start'])); m=c2.selectbox('Compromisso',['Geral']+[m['id'] for m in meetings],format_func=lambda i:next((m['title'] for m in meetings if m['id']==i),i)); local=st.text_input('Via, ponte, interseção ou bairro'); coords=st.text_input('Coordenadas / referência espacial'); kind=st.selectbox('Tipo',['Gargalo viário','Ponte/travessia','Acesso industrial','Segurança','Mobilidade ativa','Transporte coletivo','Inundação/risco','Expansão','Outro']); obs=st.text_area('Observação objetiva'); hypothesis=st.text_area('Hipóteses, causas e impactos a verificar'); source=st.text_input('Fonte / referência técnica'); photo=st.text_input('Referência da fotografia (não faz upload)'); project=st.text_input('Projeto mencionado')
            if st.form_submit_button('Registrar observação'):
                if not local.strip() or not obs.strip(): st.error('Informe local e observação.')
                else: add('field',dict(date=str(d),visit=vid,meeting=m,local=local,coords=coords,kind=kind,observation=obs,hypothesis=hypothesis,source=source,photo=photo,project=project)); st.rerun()
        df([x for x in s['field'] if x['visit']==vid]); remove_record('field','campo',vid)
    else:
        st.subheader('Encaminhamentos e pendências')
        with st.form(key('actions'+vid)):
            m=st.selectbox('Compromisso',['Geral']+[m['id'] for m in meetings],format_func=lambda i:next((m['title'] for m in meetings if m['id']==i),i)); description=st.text_area('Encaminhamento'); c1,c2=st.columns(2); owner=c1.text_input('Responsável'); due=c2.text_input('Prazo acordado',placeholder='AAAA-MM-DD'); notes=st.text_area('Formato / canal / observações')
            if st.form_submit_button('Incluir encaminhamento'):
                if not description.strip(): st.error('Informe o encaminhamento.')
                else: add('actions',dict(visit=vid,meeting=m,description=description,owner=owner,due=due,status='Pendente',notes=notes)); st.rerun()
        actions=[x for x in s['actions'] if x['visit']==vid]; df(actions)
        if actions:
            id=st.selectbox('Atualizar encaminhamento',[x['id'] for x in actions],format_func=lambda i:next(x['description'] for x in actions if x['id']==i),key=key('actionid'+vid)); r=next(x for x in actions if x['id']==id)
            with st.form(key('actionedit'+id)):
                statuses=['Pendente','Em andamento','Concluído','Bloqueado','Cancelado']; status=st.selectbox('Situação',statuses,index=idx(statuses,r.get('status'))); owner=st.text_input('Responsável',r.get('owner','')); due=st.text_input('Prazo',r.get('due','')); notes=st.text_area('Observações',r.get('notes',''))
                if st.form_submit_button('Atualizar encaminhamento'): r.update(status=status,owner=owner,due=due,notes=notes); change(); st.rerun()
        remove_record('actions','encaminhamento',vid)
