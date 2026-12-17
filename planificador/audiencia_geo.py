"""IP-to-area lookup; zero network requests and no persisted IPs.

Only the verified ingress gateway supplies the internal client address.
No coordinates, street address, ASN or IP leave this module.
"""
import ipaddress
import re
import unicodedata
from collections import Counter

UNKNOWN = ('ZZ', '', '')
MIN_CELL = 5


def _name(value):
    if not isinstance(value, str):
        return ''
    value = unicodedata.normalize('NFC', value).strip()[:80]
    if not value or not value[0].isalnum():
        return ''
    return ''.join(c for c in value if c.isalnum() or unicodedata.category(c).startswith('M')
                   or c in " .-'’")[:80].strip()


def _names(record):
    names = record.get('names', {}) if isinstance(record, dict) else {}
    return _name(names.get('en')) if isinstance(names, dict) else ''


def lookup(reader, raw):
    try:
        if not isinstance(raw, str) or len(raw)>45 or '%' in raw:
            return UNKNOWN
        addr = ipaddress.ip_address(raw)
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
            addr = addr.ipv4_mapped
        if not addr.is_global or addr.is_multicast or addr.is_reserved:
            return UNKNOWN
        record = reader.get(str(addr)) or {}
        country = record.get('country', {}).get('iso_code', '')
        if not isinstance(country, str) or not re.fullmatch('[A-Z]{2}', country):
            return UNKNOWN
        subdivisions = record.get('subdivisions') or []
        region = _names(subdivisions[0]) if subdivisions else ''
        city = _names(record.get('city', {}))
        return country, region, city
    except Exception:
        # A faulty database must not break a visit or any competition operation.
        return UNKNOWN


def aggregate(rows):
    """Report geographic views, never per-session location or coordinates."""
    countries, regions, cities = Counter(), Counter(), Counter()
    for country, region, city, visits in rows:
        countries[country] += visits
        if country != 'ZZ':
            regions[f'{country} / {region}' if region else f'{country} / ?'] += visits
            cities[f'{country} / {region or "?"} / {city}' if city else f'{country} / ?'] += visits
    def bounded(counter):
        result = {k:v for k,v in counter.items() if v>=MIN_CELL}
        omitted = sum(v for v in counter.values() if v<MIN_CELL)
        if omitted:
            result['OTHER'] = omitted
        return dict(sorted(result.items()))
    return dict(countries=bounded(countries), regions=bounded(regions), cities=bounded(cities))
