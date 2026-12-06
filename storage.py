import base64, copy, json, re
from datetime import datetime, timezone
from urllib.parse import quote
import requests
from catalogo import PRODUCTS, DATA_REQUESTS, MEETINGS, PREP, CLOSE, POST

VERSION=1
TASK_STATUS=['Não iniciado','Em andamento','Bloqueado','Concluído','Não aplicável']
DATA_STATUS=['Não solicitado','Solicitado','Recebido parcialmente','Recebido','Validado','Indisponível']
MEETING_STATUS=['Planejado','Realizado','Parcial','Reagendado','Cancelado']

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def fresh():
    return {'schema':VERSION,'updated_at':now(),'tasks':{},'data':{},'meetings':{},'visits':{},'extra_visits':[], 'extra_meetings':[], 'hours':[], 'field':[], 'actions':[], 'projects':[], 'products':{}}

def validate(raw):
    if not isinstance(raw,dict) or raw.get('schema')!=VERSION: raise ValueError('Backup incompatível: versão de esquema não suportada.')
    result=fresh()
    for k in result:
        if k not in raw: continue
        v=raw[k]
        if type(v) is not type(result[k]): raise ValueError(f'Campo inválido: {k}')
        if isinstance(v,dict) and any(not isinstance(x,dict) for x in v.values()): raise ValueError(f'Registro inválido: {k}')
        if isinstance(v,list) and any(not isinstance(x,dict) for x in v): raise ValueError(f'Registro inválido: {k}')
        result[k]=copy.deepcopy(v)
    for v in result['tasks'].values():
        if v.get('status','Não iniciado') not in TASK_STATUS: raise ValueError('Status de tarefa inválido.')
        if not isinstance(v.get('checks',[]),list): raise ValueError('Checklist inválido.')
    for v in result['meetings'].values():
        if v.get('status','Planejado') not in MEETING_STATUS or not isinstance(v.get('checks',[]),list): raise ValueError('Registro de reunião inválido.')
    for v in result['data'].values():
        if v.get('status','Não solicitado') not in DATA_STATUS: raise ValueError('Status de dado inválido.')
    for v in result['visits'].values():
        if any(not isinstance(v.get(k,[]),list) for k in ['prep','close','post']): raise ValueError('Checklist de visita inválido.')
    for v in result['hours']:
        if v.get('product') not in {p['id'] for p in PRODUCTS} or not isinstance(v.get('hours'),(int,float)) or not 0<v['hours']<=24: raise ValueError('Lançamento de horas inválido.')
    for v in result['extra_visits']:
        if not all(isinstance(v.get(k),str) for k in ['id','title','start','end','objective']): raise ValueError('Visita personalizada inválida.')
    for v in result['extra_meetings']:
        if not all(isinstance(v.get(k),str) for k in ['id','visit','date','time','title','role','owner','where','source','objective','opening','result','warning']) or not isinstance(v.get('agenda'),list) or not isinstance(v.get('requests'),list) or not isinstance(v.get('blocks'),list): raise ValueError('Reunião personalizada inválida.')
        if any(not isinstance(b,dict) or not isinstance(b.get('items'),list) or not isinstance(b.get('title'),str) for b in v['blocks']): raise ValueError('Bloco de reunião inválido.')
    return result

def dumps(state): return json.dumps(state,ensure_ascii=False,indent=2).encode('utf-8')
def loads(data): return validate(json.loads(data.decode('utf-8-sig')))

def tasks_progress(state,product=None):
    tasks=[t for p in PRODUCTS if product is None or p['id']==product for t in p['tasks']]
    statuses=[state['tasks'].get(t['id'],{}).get('status','Não iniciado') for t in tasks]
    done=statuses.count('Concluído'); na=statuses.count('Não aplicável'); applicable=len(tasks)-na
    return done,applicable,na,(done/applicable if applicable else 0)

def github_config(raw):
    repo=str(raw['repo']); path=str(raw.get('path','progresso.json')); branch=str(raw.get('branch','main'))
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise ValueError('Formato de repositório inválido.')
    if not path or path.startswith('/') or '..' in path.split('/'): raise ValueError('Caminho inválido.')
    return repo,path,branch,str(raw['token'])

def github_request(config,method='GET',payload=None,repo_only=False):
    repo,path,branch,token=github_config(config)
    url=f'https://api.github.com/repos/{repo}' + ('' if repo_only else f'/contents/{quote(path,safe="/")}')
    headers={'Authorization':f'Bearer {token}','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
    r=requests.request(method,url,headers=headers,params={'ref':branch} if method=='GET' and not repo_only else None,json=payload,timeout=15)
    if r.status_code==404 and not repo_only and method=='GET': return None
    if not r.ok: raise RuntimeError(f'GitHub retornou HTTP {r.status_code}. Verifique acesso, branch e token; não houve confirmação da operação.')
    return r.json()

def check_private(config):
    data=github_request(config,repo_only=True)
    if data.get('private') is not True or data.get('visibility')!='private': raise ValueError('Persistência recusada: o repositório de dados deve ser privado.')

def github_load(config):
    check_private(config); data=github_request(config)
    if data is None: return None,None
    if data.get('encoding')!='base64' or not data.get('sha'): raise ValueError('Arquivo de dados inválido ou muito grande.')
    return loads(base64.b64decode(data['content'])),data['sha']

def github_save(config,state,expected_sha):
    check_private(config)
    current=github_request(config); current_sha=current.get('sha') if current else None
    if current_sha!=expected_sha: raise RuntimeError('Conflito: arquivo remoto mudou. Exporte seu backup, recarregue e reconcilie antes de salvar.')
    _,_,branch,_=github_config(config)
    payload={'message':'Atualiza progresso Rio do Sul 2050','content':base64.b64encode(dumps(state)).decode(),'branch':branch}
    if expected_sha: payload['sha']=expected_sha
    result=github_request(config,'PUT',payload)
    return result['content']['sha']
