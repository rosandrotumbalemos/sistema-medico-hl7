# Dockerfile — E6 Ingest API
# Empacota a aplicação para rodar em qualquer servidor com Docker

FROM python:3.11-slim

# Diretório de trabalho dentro do container
WORKDIR /app

# Copia e instala as dependências primeiro (aproveita o cache do Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código
COPY . .

# Porta que a API vai escutar
EXPOSE 8000

# Comando para iniciar a API
CMD ["python", "main.py"]
