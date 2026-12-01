# Appeal Kit website on a Hugging Face Space (Docker SDK). Staged into the appeal-kit-site repo by web/stage_streamlit.py.
FROM python:3.12-slim
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt
COPY appealkit ./appealkit
COPY web ./web
COPY data/raw ./data/raw
USER user
ENV APPEALKIT_DATA=/app/data/raw
EXPOSE 7860
# --no-access-log: addresses must not be logged
CMD ["uvicorn", "web.app:app", "--host", "0.0.0.0", "--port", "7860", "--no-access-log"]
