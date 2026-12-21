FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 MPLCONFIGDIR=/tmp/mpl OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=build_ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home student && chown student:student /app
COPY --chown=student:student analysis.py verify.py template.html Presentation.pdf Walkthrough.md ./
COPY --chown=student:student data/ data/
USER student
EXPOSE 8080
CMD ["sh", "-ec", "python analysis.py && python verify.py && mkdir -p public && cp Dashboard.html public/index.html && cp Presentation.pdf Walkthrough.md public/ && cp -r results data public/ && exec python -m http.server 8080 --directory public"]
