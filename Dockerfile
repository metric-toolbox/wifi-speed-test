FROM python:3.13-slim
WORKDIR /app
COPY server.py index.html admin.html ./
RUN useradd --uid 10001 --create-home app && mkdir -p /app/data && chown app:app /app/data
USER app
ENV PORT=8080
EXPOSE 8080
CMD ["python", "server.py"]
