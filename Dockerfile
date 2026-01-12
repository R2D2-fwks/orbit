FROM alpine:latest
FROM continuumio/miniconda3:latest

EXPOSE 80
EXPOSE 1900/tcp
WORKDIR /app
COPY . .
RUN conda config --set ssl_verify False
RUN conda env create -f env.yml && conda clean --all --yes
RUN pip install --upgrade certifi
ENTRYPOINT ["conda", "run", "--no-capture-output", "-n", "actorenv"]
RUN pip install -r requirements.txt
CMD ["python", "start.py"]
