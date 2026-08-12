# Define a imagem base como Python 3.12 no Alpine 3.21
FROM python:3.12-alpine3.21

# Define o mantenedor da imagem
LABEL maintainer="oauth2-system"

# Configuração para evitar a criação de arquivos de bytecode .pyc
ENV PYTHONDONTWRITEBYTECODE 1

# Configuração para desabilitar o buffering de saída padrão do Python
ENV PYTHONUNBUFFERED 1

# Copia os arquivos do diretório local para o contêiner
COPY ./requirements.txt /requirements.txt
COPY ./scripts /scripts
COPY ./ServerOAuth /ServerOAuth

# Define o diretório de trabalho para /ServerOAuth
WORKDIR /ServerOAuth

# Expõe a porta 9004 do contêiner para o host
EXPOSE 9004

# Instala as dependências necessárias para o contêiner
RUN apk add --no-cache su-exec postgresql-client \
    && python -m venv /py \
    && /py/bin/python -m pip install -U pip setuptools wheel \
    && apk add --update --no-cache --virtual .tmp-deps \
    build-base postgresql-dev musl-dev linux-headers \
    && /py/bin/pip install -r /requirements.txt \
    && apk del .tmp-deps \
    && adduser --disabled-password --no-create-home app \
    && mkdir -p /vol/web/static \
    && mkdir -p /vol/web/media \
    && chmod -R 755 /vol \
    && chmod -R +x /scripts

# Define a codificação de entrada/saída padrão do Python como UTF-8
ENV PYTHONIOENCODING=UTF-8

# Adiciona o diretório de scripts e o diretório binário do ambiente virtual Python ao PATH
ENV PATH="/scripts:/py/bin:$PATH"

# Define o comando padrão a ser executado quando o contêiner for iniciado
CMD ["run.sh"]
