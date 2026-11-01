FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src/rag_knowledge

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY docs/ ./docs/
COPY src/rag_knowledge/ ./src/rag_knowledge/

EXPOSE 8501

CMD ["streamlit", "run", "src/rag_knowledge/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
