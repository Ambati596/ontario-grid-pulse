FROM python:3.12-slim
WORKDIR /app
COPY requirements-extract.txt .
RUN pip install --no-cache-dir -r requirements-extract.txt
COPY extract ./extract
COPY load ./load
CMD ["python", "-m", "extract.ieso_demand"]