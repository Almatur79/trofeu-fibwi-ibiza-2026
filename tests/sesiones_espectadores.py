"""Loopback-only concurrent viewer journeys for the isolated nine-field trial."""
import asyncio
from collections import Counter
import gzip
import json
import random
from time import perf_counter


async def viewers(users, port, host, validate, *, cold_percent):
    codes = Counter()
    failures = Counter()
    elapsed = {}
    in_flight = peak = 0
    full_feed = conditional_feed = 0
    body_bytes = 0
    active = peak_active = 0
    observed_events = 0
    first_update = None
    opened = perf_counter()

    async def get(path, etag=None):
        nonlocal in_flight, peak, full_feed, conditional_feed, body_bytes, observed_events, first_update
        in_flight += 1
        peak = max(peak, in_flight)
        start = perf_counter()
        writer = None
        try:
            async with asyncio.timeout(12):
                reader, writer = await asyncio.open_connection('127.0.0.1', port)
                condition = f'If-None-Match: {etag}\r\n' if etag else ''
                writer.write((f'GET {path} HTTP/1.1\r\nHost: {host}\r\nAccept-Encoding: gzip\r\n'
                              f'{condition}Connection: close\r\n\r\n').encode())
                await writer.drain()
                headers = await reader.readuntil(b'\r\n\r\n')
                status = int(headers.split()[1])
                header_map = dict(line.split(b': ',1) for line in headers.split(b'\r\n')[1:] if b': ' in line)
                header_map = {key.lower():value for key,value in header_map.items()}
                content = await reader.read()
                body_bytes += len(content)
                kind = 'inventario' if path == '/api/publico' else 'navegación'
                codes[f'{kind}:{status}'] += 1
                elapsed.setdefault(kind, []).append((perf_counter()-start)*1000)
                if kind != 'inventario':
                    return None
                if status == 304:
                    if content or etag is None:
                        failures['304 inválido'] += 1
                    conditional_feed += 1
                    return etag
                if status != 200:
                    return etag
                full_feed += 1
                if header_map.get(b'content-encoding') == b'gzip':
                    content = gzip.decompress(content)
                if not validate(content):
                    failures['inventario inválido'] += 1
                matches=json.loads(content)['matches']
                goal_count=sum((m['home_score'] or 0)+(m['away_score'] or 0) for m in matches)
                if goal_count and first_update is None:
                    first_update=round(perf_counter()-opened,3)
                observed_events=max(observed_events,goal_count)
                return header_map.get(b'etag', b'').decode() or None
        except (OSError,ValueError,EOFError,TimeoutError) as error:
            failures[type(error).__name__] += 1
            return etag
        finally:
            in_flight -= 1
            if writer:
                writer.close()

    async def visit(index):
        nonlocal active, peak_active
        # The visitor remains active while browsing SPA results, standings and teams.
        # Those tabs are client-side. One fifth of visitors also open the lazy Quiz.
        await asyncio.sleep(index * 10 / users)
        active += 1
        peak_active = max(peak_active, active)
        try:
            if index % 100 < cold_percent:
                await get('/')
            tag = await get('/api/publico')
            jitter = random.Random(index).uniform(20,30)
            if index % 5 == 0:
                await asyncio.sleep(4)
                await get('/lib/quiz/Trofeu_Quiz_Challenge_2026.json')
                await asyncio.sleep(jitter-4)
            else:
                await asyncio.sleep(jitter)
            await get('/api/publico', tag)
        finally:
            active -= 1

    await asyncio.gather(*(visit(index) for index in range(users)))
    percentile = {}
    for kind, samples in elapsed.items():
        samples.sort()
        percentile[kind] = round(samples[int((len(samples)-1)*.95)],2)
    return dict(sesiones=users, inicios_en_frio_pct=cold_percent,
                sesiones_solapadas=peak_active, solicitudes_solapadas=peak,
                estados=dict(codes), fallos=dict(failures), p95_ms=percentile,
                inventarios_completos=full_feed,revalidaciones=conditional_feed,
                bytes_cuerpo=body_bytes, primer_marcador_actualizado_s=first_update,
                goles_observados=observed_events, duracion_s=round(perf_counter()-opened,2))
