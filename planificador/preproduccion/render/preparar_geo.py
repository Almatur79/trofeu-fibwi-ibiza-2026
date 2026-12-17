"""Install the pinned free DB-IP release during an explicitly enabled build.

No visitor IPs are sent to DB-IP. The checksum is the release SHA1 published
by DB-IP; emit SHA256 of the acquired archive for build evidence.
"""
from pathlib import Path
import gzip
import hashlib
import tempfile
import urllib.request

URL='https://download.db-ip.com/free/dbip-city-lite-2026-12.mmdb.gz'
SHA1='a7403d07372b8165fa2012ad9fb8ef6aea0b4a1e'
TARGET=Path('/app/geo/dbip-city-lite.mmdb')
MAX_ARCHIVE=160*1024**2
MAX_DATABASE=350*1024**2

def main():
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        archive=Path(work)/'database.gz'
        h=hashlib.sha1()
        sha256=hashlib.sha256()
        total=0
        with urllib.request.urlopen(URL,timeout=60) as source,archive.open('wb') as out:
            while chunk:=source.read(1024*1024):
                total+=len(chunk)
                if total>MAX_ARCHIVE:raise ValueError('Database download exceeds budget')
                h.update(chunk);sha256.update(chunk);out.write(chunk)
        if h.hexdigest()!=SHA1:raise ValueError('DB-IP archive checksum mismatch')
        total=0
        with gzip.open(archive,'rb') as source,TARGET.open('wb') as out:
            while chunk:=source.read(1024*1024):
                total+=len(chunk)
                if total>MAX_DATABASE:raise ValueError('Database exceeds budget')
                out.write(chunk)
        import maxminddb
        with maxminddb.open_database(TARGET,mode=maxminddb.MODE_MMAP) as reader:
            reader.metadata()
        TARGET.chmod(0o444)
        print('DB-IP City Lite December 2026 archive SHA256:',sha256.hexdigest())

if __name__=='__main__':main()
