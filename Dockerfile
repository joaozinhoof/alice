FROM python:3.12-slim
WORKDIR /app
COPY alice_brain.py alice_config.py alice_db.py alice_server.py ./
COPY public ./public
ENV PYTHONUNBUFFERED=1
EXPOSE 8088
CMD ["python", "alice_server.py"]
