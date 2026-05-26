FROM python:3.8

# Unbuffered logs (so container logs stream in real time) and no .pyc files.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY app/ /app

WORKDIR /app

RUN chmod +x ./run_api.sh \
    && useradd --create-home api \
    && chown -R api /app

USER api

CMD [ "./run_api.sh" ]
