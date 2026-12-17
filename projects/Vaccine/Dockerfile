# Vaccine — imagen con Python 3.12 y el escáner. Sin dependencias externas
# para `vaccine` (solo stdlib). El lab MySQL instala pymysql y lo usa.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY . /app
RUN chmod 0755 /app/vaccine /app/tests/lab_sqlite.py /app/tests/lab_mysql.py

CMD ["sleep", "infinity"]
