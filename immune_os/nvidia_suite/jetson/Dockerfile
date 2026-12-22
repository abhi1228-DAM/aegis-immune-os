# Portable CPU simulation baseline for a Linux ARM64 Jetson host; NOT a hardware controller.
FROM python:3.13-slim
WORKDIR /app
COPY . /app
RUN useradd --create-home aegis && mkdir /data && chown aegis:aegis /data
USER aegis
EXPOSE 8893
# server binds loopback; host networking on Linux is required to view it locally.
CMD ["python","server.py","--port","8893","--audit","/data/audit.jsonl"]
