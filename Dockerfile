# A API do Fauna BR. O Ollama fica fora desta imagem (ver compose.yaml).
FROM python:3.12-slim

RUN pip install --no-cache-dir "uv>=0.9,<1"
WORKDIR /app
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_NO_CACHE=1 PATH="/app/.venv/bin:$PATH"

# As bibliotecas vêm antes do código: mudar um .py não baixa tudo de novo (cache de camadas).
# --frozen usa exatamente as versões do uv.lock.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

# Roda sem ser root. A pasta do índice já nasce com o dono certo, e o volume herda isso.
RUN useradd --create-home fauna && mkdir -p dados/chroma && chown -R fauna dados
USER fauna

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/saude', timeout=4)"
# 0.0.0.0 é dentro do contêiner; quem decide o que o PC expõe é o "ports" do compose.yaml
CMD ["uvicorn", "fauna.api:app", "--host", "0.0.0.0", "--port", "8000"]
