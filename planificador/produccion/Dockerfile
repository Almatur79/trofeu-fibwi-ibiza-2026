FROM python:3.12-slim
WORKDIR /app
COPY planificacion/requirements.txt planificador/preproduccion/requisitos.txt /requirements/
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    pip install --no-cache-dir -r /requirements/requirements.txt -r /requirements/requisitos.txt
COPY index.html planner-core.js planner-ui.js ./
COPY planificacion/ planificacion/
COPY planificador/ planificador/
USER 65534:65534
ENTRYPOINT ["python","planificador/servidor.py","--integrated"]
