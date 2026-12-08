FROM python:3.12-slim
WORKDIR /app
COPY requirements-runtime.txt ./
RUN pip install --no-cache-dir -r requirements-runtime.txt
COPY app ./app
COPY contracts/v1.json contracts/v2.json ./app/fixtures/contracts/
COPY docs/changelog.md ./app/fixtures/docs/changelog.md
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
