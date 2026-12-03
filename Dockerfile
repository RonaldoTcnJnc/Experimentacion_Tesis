FROM python:3.14.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=42 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --upgrade pip==26.2.2 && \
    python -m pip install --no-cache-dir -r requirements.txt

COPY . /app
CMD ["python", "run_all.py", "--run-id", "reproducible"]
