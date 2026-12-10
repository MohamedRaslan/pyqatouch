# Local use only: the fake QA Touch API and the pyqatouch CLI in one image.
# Nothing here is published; `docker compose build` builds it on your machine.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYQATOUCH_FAKE_HOST=0.0.0.0 \
    PYQATOUCH_FAKE_PORT=8080

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install .

RUN useradd --create-home --uid 1000 pyqatouch
USER pyqatouch

EXPOSE 8080
HEALTHCHECK --interval=5s --timeout=3s --start-period=3s --retries=10 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).status == 200 else 1)"

# The default process is the fake; the `cli` service overrides the entrypoint.
CMD ["python", "-m", "pyqatouch.fake"]
