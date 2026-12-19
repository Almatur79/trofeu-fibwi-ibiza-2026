FROM golang:1.26-bookworm AS gateway
WORKDIR /build
COPY planificador/fiabilidad/gateway/main.go .
RUN CGO_ENABLED=0 go build -trimpath -o /trofeu-gateway main.go

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends postgresql postgresql-client && \
    rm -rf /var/lib/apt/lists/* && useradd --system --create-home ensayo
WORKDIR /app
COPY planificador/preproduccion/requisitos.txt planificacion/requirements.txt /requirements/
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    pip install --no-cache-dir -r /requirements/requisitos.txt -r /requirements/requirements.txt
COPY --from=gateway /trofeu-gateway /usr/local/bin/trofeu-gateway
COPY --chown=ensayo:ensayo docs/certificacion/ docs/certificacion/
COPY --chown=ensayo:ensayo fixes/ fixes/
COPY --chown=ensayo:ensayo planificador/ planificador/
COPY --chown=ensayo:ensayo planificacion/ planificacion/
COPY --chown=ensayo:ensayo tests/ tests/
COPY --chown=ensayo:ensayo index.html planner-core.js planner-ui.js ./
COPY --chown=ensayo:ensayo lib/ lib/
USER ensayo
ENTRYPOINT ["python", "-u", "planificador/preproduccion/render/ensayo/ejecutar.py"]
COPY --chown=ensayo:ensayo planificador/preproduccion/render/ensayo/supabase-root-2021.crt /etc/secrets/supabase-ca.crt
RUN python -c "from pathlib import Path; import re; p=Path('index.html'); s=p.read_text(); s=re.sub(r'https://[a-z0-9]+[.]supabase[.]co/(rest|auth)/v1/',r'/sandbox/\\1/v1/',s); s=re.sub(r'sb_publishable_[A-Za-z0-9_-]+','',s); p.write_text(s)"
