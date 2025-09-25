FROM python:3.11-slim

# Installer les dépendances système nécessaires pour pyodbc + SQL Server ODBC Driver
RUN apt-get update && apt-get install -y \
    gnupg \
    curl \
    ca-certificates \
    unixodbc \
    unixodbc-dev \
    gcc \
    g++ \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    && curl -sSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > /usr/share/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Définir le dossier de travail
WORKDIR /app

# Copier les dépendances Python
COPY requirements.txt .

# Installer les paquets Python
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Copier le reste de l’application
COPY . .

# Lancer l'application FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
