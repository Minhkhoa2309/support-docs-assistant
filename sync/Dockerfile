FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY docsync/ docsync/
COPY main.py .

# `docker run <image>` and `docker run <image> main.py` both run one Sync run.
ENTRYPOINT ["python"]
CMD ["main.py"]
