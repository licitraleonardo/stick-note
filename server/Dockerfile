# Si costruisce dalla RADICE del repo, non da server/:
#   docker build -f server/Dockerfile -t stick-note .
# Servono anche schema/, tools/ e prompts/: le regole e i prompt non si duplicano qui.
FROM python:3.12-slim

WORKDIR /srv
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt

COPY schema/ schema/
COPY tools/ tools/
COPY prompts/ prompts/
COPY server/__init__.py server/__init__.py
COPY server/app/ server/app/

ENV PORT=8080 PYTHONUNBUFFERED=1
CMD exec uvicorn server.app.main:app --host 0.0.0.0 --port ${PORT}
