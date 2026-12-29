FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# First copy the data files to PostgreSQL, then start the API.
CMD ["sh", "-c", "python load_data.py && exec uvicorn main:app --host 0.0.0.0 --port 8000"]
