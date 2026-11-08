FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
# planted: secret baked into image layer
ENV API_KEY=fake-prod-key-9f8e7d6c5b4a
EXPOSE 5000
# planted: runs as root, no USER
CMD ["python", "app.py"]
