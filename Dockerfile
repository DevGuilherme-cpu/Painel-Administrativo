FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Dependências antes do código: o Docker reaproveita esta camada quando só o código muda.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Roda sem privilégios de administrador; a pasta recebe os arquivos do collectstatic.
RUN useradd --create-home app && mkdir -p staticfiles && chown app staticfiles
USER app

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
