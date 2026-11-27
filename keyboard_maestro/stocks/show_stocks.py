#!/usr/bin/env python3
"""Read-only Korean stock/ETF snapshot; no account, broker login, or trading API."""
import argparse
import concurrent.futures
import datetime as dt
from decimal import Decimal, InvalidOperation
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get('STOCK_POINTER_DATA_DIR',str(Path.home()/'Library/Application Support/KeyboardMaestroTools/stocks'))).expanduser()
KST=dt.timezone(dt.timedelta(hours=9))
VISIBLE_SECONDS=5

def atomic_json(p,value):
    p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,name=tempfile.mkstemp(prefix=p.name+'.',suffix='.tmp',dir=p.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
        os.replace(name,p)
    finally:
        if os.path.exists(name):os.unlink(name)

def load_json(p,default):
    try:return json.loads(p.read_text())
    except (OSError,json.JSONDecodeError):return default

def read_codes(file):
    result=[]
    for number,line in enumerate(file.read_text(encoding='utf-8-sig').splitlines(),1):
        line=line.split('#',1)[0].strip()
        for value in re.split(r'[,;\s]+',line):
            if not value:continue
            value=re.sub(r'\.(KS|KQ)$','',value.upper())
            if re.fullmatch(r'A\d{6}',value):value=value[1:]
            if not re.fullmatch(r'[0-9A-Z]{6}',value):raise ValueError(f'stocks.txt {number}행: 종목 코드를 확인하세요 ({value}). 코드만 한 줄씩 입력합니다.')
            if value not in result:result.append(value)
    return result

def parse_time(value):
    if not value:return None
    try:
        stamp=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
        return stamp.replace(tzinfo=KST) if stamp.tzinfo is None else stamp
    except (TypeError,ValueError):return None

def number(value):
    try:
        result=Decimal(str(value).replace(',','').replace('%',''))
        return result if result.is_finite() else None
    except (InvalidOperation,TypeError):return None

def format_quote(code,data,now=None):
    now=now or dt.datetime.now(KST)
    if str(data.get('itemCode',''))!=code:raise ValueError('응답 종목 코드가 다릅니다.')
    name=str(data.get('stockName') or code)
    if number(data.get('closePrice')) is None:raise ValueError('현재가를 확인할 수 없습니다.')
    after=data.get('marketSessionType') in ('afterMarket','preMarket')
    selected={'price':data.get('closePrice'),'change':data.get('fluctuationsRatio'),'timestamp':data.get('localTradedAt'),'marketStatus':data.get('marketStatus'),'session':'NXT' if after else '정규장'}
    extra=data.get('overMarketPriceInfo') or {}
    extra_time=parse_time(extra.get('localTradedAt'));regular_time=parse_time(selected['timestamp'])
    if number(extra.get('overPrice')) is not None and extra_time and (not regular_time or extra_time>regular_time):
        selected={'price':extra['overPrice'],'change':extra.get('fluctuationsRatio'),'timestamp':extra.get('localTradedAt'),'marketStatus':extra.get('overMarketStatus'),'session':'NXT'}
    price=number(selected['price']);change=number(selected['change']);stamp=parse_time(selected['timestamp'])
    if price is None or price<0 or change is None:raise ValueError('시세 형식이 올바르지 않습니다.')
    direction=1 if change>0 else -1 if change<0 else 0
    status=selected['session'] if selected['marketStatus']=='OPEN' else selected['session']+' 마감'
    if data.get('tradeStopType',{}).get('name') not in (None,'TRADING'):status+=' · 거래정지'
    delay=data.get('delayTime') or data.get('stockExchangeType',{}).get('delayTime') or 0
    if (number(delay) or Decimal(0))>0:status+=' · 지연'
    if stamp:
        local=stamp.astimezone(KST);display_time=local.strftime('%H:%M:%S') if local.date()==now.date() else local.strftime('%m/%d %H:%M')
    else:display_time='시세시각 미제공'
    return {'code':code,'name':name,'price':f'{price:,.0f}원','change':f'{change:+.2f}%' if change else '0.00%','direction':direction,'status':status,'timestamp':selected['timestamp'] or '', 'timeLabel':'시세 '+display_time,'cached':False,'error':False}

def fetch_quote(code):
    request=Request('https://m.stock.naver.com/api/stock/'+code+'/basic',headers={'User-Agent':'Mozilla/5.0 (Macintosh) StockPointer/1.0','Referer':'https://m.stock.naver.com/'})
    with urlopen(request,timeout=5) as response:
        raw=response.read(2*1024*1024)
        data=json.loads(raw)
    return format_quote(code,data)

def collect(codes):
    cache=load_json(DATA/'cache.json',{})
    quotes={};errors={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8,max(1,len(codes)))) as pool:
        futures={pool.submit(fetch_quote,code):code for code in codes}
        for future in concurrent.futures.as_completed(futures):
            code=futures[future]
            try:quotes[code]=future.result()
            except Exception as error:
                errors[code]=str(error)
                if code in cache:
                    quotes[code]={**cache[code],'cached':True,'status':cache[code].get('status','')+' · 캐시','error':False}
                else:quotes[code]={'code':code,'name':code,'price':'조회 실패','change':'—','direction':0,'status':'통신·종목코드 확인','timestamp':'','timeLabel':'시세 없음','cached':False,'error':True}
    for code,value in quotes.items():
        if not value['cached'] and not value['error']:cache[code]=value
    atomic_json(DATA/'cache.json',cache)
    now=dt.datetime.now(KST)
    return {'duration':VISIBLE_SECONDS,'generatedAt':now.isoformat(),'headerTime':now.strftime('%H:%M:%S'),'rows':[quotes[code] for code in codes],'source':'네이버 금융 · 전일 종가 대비 · 시세 지연 가능','errors':errors}

def dismiss_previous(binary):
    saved=load_json(DATA/'hud.json',{})
    pid=saved.get('pid')
    if not isinstance(pid,int):return
    try:
        command=subprocess.run(['/bin/ps','-p',str(pid),'-o','comm='],capture_output=True,text=True,timeout=2).stdout.strip()
        if command==str(binary):os.kill(pid,signal.SIGTERM)
    except (OSError,subprocess.TimeoutExpired):pass

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--json',action='store_true');parser.add_argument('--wait',action='store_true');args=parser.parse_args()
    DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (DATA/'request.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:print('이미 시세를 조회 중입니다.');return
        codes=read_codes(BASE/'stocks.txt')
        if not codes:
            payload={'duration':VISIBLE_SECONDS,'headerTime':dt.datetime.now(KST).strftime('%H:%M:%S'),'rows':[],'source':'stocks.txt에 종목 코드를 한 줄씩 입력하세요.','errors':{}}
        else:payload=collect(codes)
        if args.json:print(json.dumps(payload,ensure_ascii=False,indent=2));return
        binary=DATA/'StockPointerHUD'
        if not binary.is_file():raise RuntimeError('시세 표시 도구를 먼저 설치하세요: python3 ~/dotfiles/keyboard_maestro/stocks/install.py')
        dismiss_previous(binary)
        file=DATA/'sessions'/(dt.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+str(os.getpid())+'.json');atomic_json(file,payload)
        process=subprocess.Popen([str(binary),'--payload',str(file)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        atomic_json(DATA/'hud.json',{'pid':process.pid,'payload':str(file),'startedAt':dt.datetime.now(KST).isoformat()})
        print(f'{len(codes)}종목 표시 · {VISIBLE_SECONDS}초 후 자동 닫힘')
        if args.wait:
            started=time.monotonic();code=process.wait(timeout=10)
            if code:raise RuntimeError(f'HUD 종료 코드: {code}')
            print(f'HUD_LIFETIME_SECONDS={time.monotonic()-started:.2f}')

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(str(error),file=sys.stderr)
        try:
            subprocess.run(['/usr/bin/osascript','-e','on run argv\ndisplay notification (item 1 of argv) with title "마우스 주식 시세"\nend run',str(error)],capture_output=True,timeout=5)
        except Exception:pass
        raise SystemExit(1)
