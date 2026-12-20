"""Burst benchmark for the local authorized trial only."""
import argparse
import asyncio
from collections import Counter
import hashlib
import gzip
import errno
import resource
import json
import math
import time
from urllib.request import urlopen


async def burst(users,port,digest,validate=None, *, tls=None, spread=0, host=None, etag=None):
    request_host=host or f'127.0.0.1:{port}'
    conditional=f'If-None-Match: {etag}\r\n' if etag else ''
    gate=asyncio.Event()
    entered=0
    peak=0
    failures=Counter()
    async def request(index):
        nonlocal entered,peak
        await gate.wait()
        if spread:
            await asyncio.sleep(spread*index/users)
        entered+=1
        peak=max(peak,entered)
        start=time.perf_counter()
        writer=None
        phase="connect"
        try:
            async with asyncio.timeout(12):
                reader,writer=await asyncio.open_connection('127.0.0.1',port,ssl=tls)
                phase="send"
                writer.write(f'GET /api/publico HTTP/1.1\r\nHost: {request_host}\r\nAccept-Encoding: gzip\r\n{conditional}Connection: close\r\n\r\n'.encode())
                await writer.drain()
                phase="headers"
                headers=await reader.readuntil(b'\r\n\r\n')
                status=headers.split()[1].decode()
                phase="body"
                payload=await reader.read()
                transferred=len(payload)
                if status=='200' and b'content-encoding: gzip' in headers.lower():
                    payload=gzip.decompress(payload)
                if status=='304':
                    reason=status if etag and not payload else '304_invalido'
                elif status!='200':
                    reason=status
                else:
                    fingerprint=hashlib.sha256(payload).digest()
                    verified=validate(payload,fingerprint) if validate else fingerprint==digest
                    reason='200' if verified else 'cuerpo_distinto'
                return reason,time.perf_counter()-start,transferred
        except (OSError,ValueError,EOFError,TimeoutError) as exc:
            detail=errno.errorcode.get(getattr(exc,'errno',None),type(exc).__name__)
            failures[f'{phase}:{detail}']+=1
            return type(exc).__name__,time.perf_counter()-start,0
        finally:
            entered-=1
            if writer:
                writer.close()
    tasks=[asyncio.create_task(request(index)) for index in range(users)]
    await asyncio.sleep(0)
    start=time.perf_counter()
    gate.set()
    sample=await asyncio.gather(*tasks)
    times=sorted(duration for code,duration,_ in sample if code in ('200','304'))
    def pct(q):
        return round(times[max(0,math.ceil(q*len(times))-1)]*1000,1) if times else None
    return {'usuarios':users,'solapamiento_cliente':peak,'resultados':dict(Counter(code for code,_,_ in sample)),
            'bytes_cuerpo':sum(size for _,_,size in sample),'fallos_transporte':dict(failures),'limite_fd':list(resource.getrlimit(resource.RLIMIT_NOFILE)),
            'p50_ms_ok':pct(.5),'p95_ms_ok':pct(.95),'p99_ms_ok':pct(.99),'total_s':round(time.perf_counter()-start,3)}


async def main(port, historical=False):
    for users in ((100,500,1000,2500,5000) if historical else (500,1000)):
        with urlopen(f'http://127.0.0.1:{port}/api/publico',timeout=5) as r:
            payload=r.read()
        assert len(json.loads(payload)['matches'])==146
        print(json.dumps(await burst(users,port,hashlib.sha256(payload).digest())),flush=True)
        await asyncio.sleep(.8)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,choices=(3011,3012),default=3011)
    parser.add_argument('--historical',action='store_true')
    args=parser.parse_args()
    asyncio.run(main(args.port,args.historical))
