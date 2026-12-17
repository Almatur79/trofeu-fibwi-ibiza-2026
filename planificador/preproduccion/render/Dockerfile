FROM golang:1.26-bookworm AS gateway
WORKDIR /build
COPY planificador/fiabilidad/gateway/main.go .
RUN CGO_ENABLED=0 go build -trimpath -o /trofeu-gateway main.go

FROM python:3.12-slim
WORKDIR /app
COPY planificacion/requirements.txt planificador/preproduccion/requisitos.txt /requirements/
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    pip install --no-cache-dir -r /requirements/requirements.txt -r /requirements/requisitos.txt
COPY index.html planner-core.js planner-ui.js ./
COPY lib/ lib/
RUN python -c "from pathlib import Path; import re; p=Path('index.html'); s=p.read_text(); s=re.sub(r'https://[a-z0-9]+[.]supabase[.]co/(rest|auth)/v1/',r'/sandbox/\1/v1/',s); s=re.sub(r'sb_publishable_[A-Za-z0-9_-]+','',s); p.write_text(s)"
COPY planificacion/ planificacion/
COPY planificador/ planificador/
# Optional, explicitly enabled free DB-IP data; normal builds are unchanged.
ARG TROFEU_GEO_BUILD=0
RUN --mount=type=secret,id=proxy_ca \
    if [ "$TROFEU_GEO_BUILD" = "1" ]; then \
      if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; export SSL_CERT_FILE=/run/secrets/proxy_ca; fi; \
      pip install --no-cache-dir maxminddb==2.8.2 && python planificador/preproduccion/render/preparar_geo.py; \
    fi
COPY --from=gateway /trofeu-gateway /usr/local/bin/trofeu-gateway
USER 65534:65534
ENTRYPOINT ["python","-u","planificador/preproduccion/render/servicio.py"]
