# The web app and the server in one container, at one address.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY api/ api/
COPY kb/ kb/
COPY src/ src/
COPY --from=web /web/dist web/dist
RUN useradd --create-home app && mkdir -p api/data && chown app api/data
USER app
# Hosts such as Render and Cloud Run choose the port through PORT.
ENV PORT=8000
CMD ["sh", "-c", "exec uvicorn --factory api.main:create_app --host 0.0.0.0 --port ${PORT}"]
