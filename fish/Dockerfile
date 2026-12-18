FROM mcr.microsoft.com/playwright/python:v1.51.0-noble
WORKDIR /app
RUN pip install --no-cache-dir playwright==1.51.0
COPY fish /app/fish
USER pwuser
ENTRYPOINT ["python3","-m","fish.service"]
CMD ["--allow-origin","https://example.com"]
