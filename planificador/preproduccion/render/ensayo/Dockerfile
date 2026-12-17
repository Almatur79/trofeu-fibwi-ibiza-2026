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
COPY docs/certificacion/ docs/certificacion/
COPY fixes/ fixes/
COPY planificador/ planificador/
COPY planificacion/ planificacion/
COPY tests/ tests/
COPY index.html planner-core.js planner-ui.js ./
COPY lib/ lib/
USER ensayo
ENTRYPOINT ["python", "-u", "planificador/preproduccion/render/ensayo/ejecutar.py"]
