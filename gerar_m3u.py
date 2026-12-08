#!/usr/bin/env python3
"""Catálogo TV Online HD, reprodução FFmpeg e retenção persistente. Python >=3.11."""
from __future__ import annotations
import argparse, asyncio, base64, collections, datetime as dt, hashlib, json, os, re, shutil, sys, tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import aiohttp
from bs4 import BeautifulSoup

SITE = 'https://www.tvonlinehd.com.br/'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36'

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def save_json(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,path)

def parse_data(html):
    soup=BeautifulSoup(html,'html.parser')
    for script in soup.find_all('script'):
        text=script.get_text()
        for match in re.finditer(r'(?:var|let|const)\s+DATA\s*=\s*|window\.TV\s*=\s*',text):
            try:
                value=json.JSONDecoder().raw_decode(text[match.end():])[0]
                if isinstance(value,dict) and isinstance(value.get('channels'),list) and isinstance(value.get('categories'),list): return value
            except (ValueError,TypeError): pass
    raise ValueError('Catálogo DATA completo não encontrado. A fonte pode ter mudado; nenhum canal será apagado.')

def direct_url(value):
    if not isinstance(value,str): return ''
    if value.startswith('enc:'):
        # Transformação usada pelo próprio player público; não contorna login/DRM.
        try:
            key=b'tvonlinehd#7f3a91';raw=base64.b64decode(value[4:]);value=bytes(b^key[i%len(key)] for i,b in enumerate(raw)).decode('utf-8')
        except Exception: return ''
    return value if urlsplit(value).scheme in ('http','https') else ''

def normalize(data):
    categories={str(c['id']):str(c['name']) for c in data['categories']}
    channels={}
    for c in data['channels']:
        name=str(c.get('name',c.get('canal',''))).strip()
        if not name: raise ValueError('Canal sem nome: coleta rejeitada.')
        cid=str(c.get('id') or hashlib.sha256(name.encode()).hexdigest()[:20])
        urls=list(dict.fromkeys(filter(None,[direct_url(c.get('url',c.get('player'))),direct_url(c.get('url2',c.get('player2')))])))
        groups=[categories[str(k)] for k in c.get('categories',[]) if str(k)!='0' and str(k) in categories]
        if not groups: groups=['Sem categoria']
        channel={'id':cid,'name':name,'logo':direct_url(c.get('image',c.get('capa',''))),'groups':groups,'urls':urls}
        if cid in channels and channels[cid]!=channel: raise ValueError('ID duplicado conflitante: '+cid)
        channels[cid]=channel
    if not channels: raise ValueError('Catálogo vazio: coleta rejeitada.')
    return channels

async def collect(session, site):
    queue=[site]; visited=set(); merged={};raw_pages=[];audit=[]
    while queue:
        url=queue.pop(0)
        if url in visited: continue
        visited.add(url)
        async with session.get(url,timeout=aiohttp.ClientTimeout(total=60)) as r:
            if r.status!=200: raise RuntimeError(f'Fonte indisponível: HTTP {r.status}; estado preservado.')
            html=await r.text()
        data=parse_data(html);channels=normalize(data)
        for cid,c in channels.items():
            if cid in merged:
                c['urls']=list(dict.fromkeys(merged[cid]['urls']+c['urls']))
                c['groups']=list(dict.fromkeys(merged[cid]['groups']+c['groups']))
            merged[cid]=c
        soup=BeautifulSoup(html,'html.parser');links=[]
        for a in soup.find_all('a',href=True):
            label=a.get_text(' ',strip=True);rels=a.get('rel',[])
            if 'next' in rels or re.search(r'^(pr[oó]xim[oa](?:\s+p[aá]gina)?|mais postagens|carregar mais|older posts|next)$',label,re.I):
                next_url=urljoin(url,a['href'])
                if urlsplit(next_url).netloc==urlsplit(site).netloc and next_url not in visited: links.append(next_url)
        queue.extend(links)
        audit.append({'url':url,'channels':len(channels),'next_links':links,'categories':data['categories'],
                      'method':'Catálogo integral DATA lido do JavaScript público; filtros locais não paginam.'})
        raw_pages.append({'url':url,'data':data})
    return merged,{'pages':audit,'complete':True,'collected_at':now()},raw_pages

async def browser_audit(site, expected):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b=await p.chromium.launch(headless=True)
        try:
            page=await b.new_page(user_agent=UA)
            await page.goto(site,wait_until='domcontentloaded',timeout=90000)
            await page.wait_for_selector('.card-canal',timeout=30000)
            records=[];total=await page.locator('.card-canal').count()
            if total!=len(expected): raise ValueError(f'Browser encontrou {total}, coleta {len(expected)}: auditoria incompleta.')
            for button in await page.locator('.btn-categoria').all():
                label=await button.inner_text();await button.click()
                # Esgota controles visíveis, caso sejam acrescentados no site.
                seen=set()
                while True:
                    buttons=page.get_by_role('button',name=re.compile(r'^(carregar mais|mais postagens|pr[oó]xim[oa](?: p[aá]gina)?)$',re.I))
                    visible=[]
                    for candidate in await buttons.all():
                        if await candidate.is_visible() and await candidate.is_enabled(): visible.append(candidate)
                    if not visible: break
                    signature=await page.locator('.card-canal').evaluate_all('(xs)=>xs.map(x=>x.id).join("|")')
                    if signature in seen: raise ValueError('Controle de paginação não avançou: coleta interrompida para não truncar.')
                    seen.add(signature);await visible[0].click();await page.wait_for_timeout(1200)
                ids=await page.locator('.card-canal').evaluate_all('(xs)=>xs.map(x=>x.id.replace(/^card-/,""))')
                predicted={cid for cid,c in expected.items() if label=='Todos' or label in c['groups']}
                if set(ids)!=predicted: raise ValueError('Divergência de conteúdo na categoria '+label)
                records.append({'category':label,'count':len(ids),'all_ids_match':True})
            return {'checked_at':now(),'all_cards':total,'categories':records,'pagination_exhausted':True}
        finally: await b.close()

def classify(frames, log, timedout):
    if frames>=3: return 'active'
    if timedout or re.search(r'HTTP error (?:401|403|451|429|5\d\d)|Server returned (?:401|403|4[5]XX|429|5XX)|Connection (?:timed out|refused|reset)|Network is unreachable|Failed to resolve|Temporary failure|Name or service not known|TLS fatal|certificate verify|Input/output error',log,re.I):
        return 'uncertain'
    return 'failed'

async def decode(url, seconds, timeout, ffmpeg):
    args=[ffmpeg,'-nostdin','-hide_banner','-loglevel','info','-threads','1','-rw_timeout','10000000',
          '-user_agent',UA,'-referer',SITE,'-i',url,'-t',str(seconds),'-map','0:v:0?','-map','0:a:0?',
          '-sn','-dn','-threads','1','-progress','pipe:1','-f','null','-']
    started=asyncio.get_running_loop().time()
    proc=await asyncio.create_subprocess_exec(*args,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    timedout=False
    try: out,err=await asyncio.wait_for(proc.communicate(),timeout=timeout)
    except asyncio.TimeoutError:
        timedout=True;proc.kill();out,err=await proc.communicate()
    output=out.decode(errors='replace');log=err.decode(errors='replace')
    frames=max([int(x) for x in re.findall(r'^frame=(\d+)',output,re.M)]+[0])
    summaries=re.findall(r'video:\s*(\d+)\s*(?:KiB|kB).*?audio:\s*(\d+)\s*(?:KiB|kB)',log)
    audio_kb=max([int(a) for _,a in summaries]+[0]);video=frames>=3
    audio=audio_kb>0
    status=classify(frames,log,timedout)
    return {'url':url,'status':status,'video_decoded':video,'audio_decoded':audio,'frames':frames,'audio_kb':audio_kb,
            'exit_code':proc.returncode,'timed_out':timedout,'seconds_elapsed':round(asyncio.get_running_loop().time()-started,2),
            'error_tail':log[-2400:] if not(video and audio) else ''}

async def validate(channels,args):
    sem=asyncio.Semaphore(args.workers);cache={};done=0
    async def shared(url):
        if url not in cache:
            async def run():
                async with sem: return await decode(url,args.seconds,args.timeout,args.ffmpeg)
            cache[url]=asyncio.create_task(run())
        return await cache[url]
    async def one(cid,c):
        nonlocal done
        attempts=[];selected='';best=None
        for url in c['urls']:
            result=await shared(url);attempts.append(result)
            if result['status']=='active': best=result;selected=url;break
        if best is None:
            status='uncertain' if any(r['status']=='uncertain' for r in attempts) else 'failed'
            best={'status':status,'video_decoded':False,'audio_decoded':any(r['audio_decoded'] for r in attempts)}
        done+=1
        if done%25==0 or done==len(channels):print(f'Testados {done}/{len(channels)}',flush=True)
        return cid,{'status':best['status'],'video_decoded':best['video_decoded'],'audio_decoded':best['audio_decoded'],'selected_url':selected,'attempts':attempts}
    return dict(await asyncio.gather(*(one(cid,c) for cid,c in channels.items())))

def update_state(old,channels,results,threshold=6,freeze=False):
    state=json.loads(json.dumps(old)) if old else {'version':1,'run':0,'channels':{}}
    state['run']+=1;state['updated_at']=now();state['failure_counters_frozen']=freeze
    for cid in set(state['channels'])|set(channels):
        previous=state['channels'].get(cid)
        current=channels.get(cid)
        if not previous:
            previous={**current,'failures':0,'removed':False,'first_seen':now(),'last_good_url':'','last_active':None}
            state['channels'][cid]=previous
        if current:
            previous.update(current);previous['last_seen']=now()
        result=results.get(cid,{'status':'failed','selected_url':'','video_decoded':False,'audio_decoded':False,'attempts':[]})
        previous['last_test']=result;previous['present_in_catalog']=current is not None
        if result['status']=='active':
            previous['failures']=0;previous['removed']=False;previous['last_good_url']=result['selected_url'];previous['last_active']=now()
        elif result['status']=='failed' and not freeze:
            previous['failures']+=1
            if previous['failures']>=threshold: previous['removed']=True
        # Inconclusivo: não aumenta nem zera. Tombstones ficam para evitar reinclusão de inativos.
    return state

def clean(value): return str(value).replace('\r',' ').replace('\n',' ').replace('"',"'")
def playlist(state,confirmed=False):
    lines=['#EXTM3U','#EXTSIZE: medium']
    rows=[]
    for c in state['channels'].values():
        if c['removed']: continue
        if confirmed and c.get('last_test',{}).get('status')!='active': continue
        urls=c.get('urls',[]);url=c.get('last_good_url') or (urls[0] if urls else '')
        if not url: continue
        for group in c['groups']:rows.append((group,c['name'],c,url))
    for group,_,c,url in sorted(rows,key=lambda x:(x[0].casefold(),x[1].casefold(),x[2]['id'])):
        lines.extend([f'#EXTINF:-1 tvg-id="{clean(c["id"])}" tvg-name="{clean(c["name"])}" tvg-logo="{clean(c["logo"])}" group-title="{clean(group)}",{clean(c["name"])}',
                      '#EXTGRP:'+clean(group),'#EXTVLCOPT:http-user-agent='+UA,'#EXTVLCOPT:http-referrer='+SITE,url])
    return '\n'.join(lines)+'\n'

def atomic_text(path,text):
    path=Path(path);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(text,encoding='utf-8');os.replace(tmp,path)

async def main_async(args):
    directory=Path(args.output);directory.mkdir(parents=True,exist_ok=True)
    state_path=directory/'estado_canais.json';old=json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else None
    # Verifica FFmpeg antes de alterar qualquer saída.
    exe=shutil.which(args.ffmpeg)
    if not exe: raise RuntimeError('FFmpeg não encontrado. Instale ou use --ffmpeg CAMINHO. Nenhum estado/playlist foi alterado.')
    args.ffmpeg=exe
    async with aiohttp.ClientSession(headers={'User-Agent':UA},connector=aiohttp.TCPConnector(limit=10,limit_per_host=4)) as session:
        channels,audit,raw=await collect(session,args.site)
    if old:
        previous_seen=sum(c.get('present_in_catalog',True) for c in old['channels'].values())
        if previous_seen and len(channels)<previous_seen*0.70: raise RuntimeError('Catálogo caiu mais de 30%: coleta suspeita. Estado e playlists preservados.')
    if args.browser_audit:audit['browser']=await browser_audit(args.site,channels)
    # Também testa canais que desapareceram: um ativo permanece, mesmo ausente do catálogo.
    to_test={cid:{**c,'urls':list(dict.fromkeys(([c.get('last_good_url')] if c.get('last_good_url') else [])+c.get('urls',[])))} for cid,c in (old or {}).get('channels',{}).items()}
    for cid,c in channels.items():to_test[cid]=c
    print(f'Catálogo: {len(channels)} canais; {sum(len(c["urls"]) for c in channels.values())} opções; testando {len(to_test)} canais.',flush=True)
    results=await validate(to_test,args)
    counts=collections.Counter(r['status'] for r in results.values())
    # Falha em massa não deve causar apagão por IP/geo ou indisponibilidade do servidor.
    freeze=len(results)>=20 and counts['active']/len(results)<args.minimum_success
    state=update_state(old,channels,results,freeze=freeze)
    report={'tested_at':now(),'site':args.site,'collected':len(channels),'tested':len(results),'counts':dict(counts),
            'video_and_audio':sum(r['video_decoded'] and r['audio_decoded'] for r in results.values()),
            'video_without_audio_confirmation':sum(r['video_decoded'] and not r['audio_decoded'] for r in results.values()),
            'failure_counters_frozen':freeze,'retained':sum(not c['removed'] for c in state['channels'].values()),
            'removed_tombstones':sum(c['removed'] for c in state['channels'].values()),
            'test_seconds':args.seconds,'test_timeout':args.timeout,'workers':args.workers,'ffmpeg':args.ffmpeg,
            'limitations':['Teste neste servidor não comprova TV física, IP brasileiro, codecs aceitos pela TV nem continuidade de longa duração.',
                           'Inconclusivos não contam falha. Falha em massa ou catálogo suspeito preserva estado. Remoção ocorre na sexta falha conclusiva.',
                           'DRM, login e bloqueios de acesso não são contornados. Opções alternativas somente como fornecidas no catálogo.'],
            'channels':{cid:{'name':to_test[cid]['name'],'groups':to_test[cid]['groups'],**r} for cid,r in results.items()}}
    # Não publica caminho da máquina no relatório entregue.
    report['ffmpeg']='ffmpeg'
    save_json(directory/'fontes_site.json',raw);save_json(directory/'auditoria_coleta.json',audit)
    save_json(directory/'relatorio.json',report);save_json(state_path,state)
    atomic_text(directory/'tvonlinehd.m3u',playlist(state));atomic_text(directory/'lista_confirmada.m3u',playlist(state,True))
    summary=f'Atualização UTC: {report["tested_at"]}\nCatálogo: {len(channels)}\nVídeo confirmado: {counts["active"]}\nVídeo e áudio confirmados: {report["video_and_audio"]}\nInconclusivos: {counts["uncertain"]}\nFalhas conclusivas: {counts["failed"]}\nMantidos: {report["retained"]}\nContadores congelados: {freeze}\n'
    atomic_text(directory/'ultima_execucao.txt',summary);print(summary)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--site',default=SITE);p.add_argument('--output',default='.')
    p.add_argument('--workers',type=int,default=16);p.add_argument('--seconds',type=float,default=4)
    p.add_argument('--timeout',type=float,default=35);p.add_argument('--ffmpeg',default='ffmpeg')
    p.add_argument('--minimum-success',type=float,default=0.10)
    p.add_argument('--browser-audit',action='store_true',help='Verifica todos os filtros/categorias no Chromium; exige Playwright.')
    args=p.parse_args()
    if not 1<=args.workers<=32 or not 2<=args.seconds<=15 or not 15<=args.timeout<=90 or not 0<=args.minimum_success<=1:p.error('Valores fora dos limites seguros.')
    try: asyncio.run(main_async(args))
    except (Exception,KeyboardInterrupt) as e:
        print(f'ERRO: {e}. A execução não deve ser considerada uma atualização válida.',file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
