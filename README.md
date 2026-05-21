# Desafio MBA Engenharia de Software com IA - Full Cycle

Sistema de **Ingestão e Busca Semântica** sobre um documento PDF utilizando LangChain, PostgreSQL com a extensão pgVector e a API da OpenAI. A aplicação lê um PDF, divide o conteúdo em chunks, gera embeddings, persiste tudo num banco vetorial e disponibiliza um chat de linha de comando que responde perguntas baseando-se **exclusivamente** no conteúdo do documento.

## Stack

- Python 3.10+
- [LangChain](https://python.langchain.com/) (`langchain`, `langchain-openai`, `langchain-postgres`, `langchain-text-splitters`, `langchain-community`)
- PostgreSQL 17 com extensão [pgvector](https://github.com/pgvector/pgvector)
- OpenAI — embeddings `text-embedding-3-small` e LLM `gpt-5-nano`
- Docker / Docker Compose

## Pré-requisitos

- Python 3.10 ou superior
- Docker e Docker Compose instalados
- Conta na OpenAI com uma `OPENAI_API_KEY` válida

## Estrutura do projeto

```
.
├── docker-compose.yml
├── document.pdf
├── requirements.txt
├── .env.example
├── src/
│   ├── ingest.py
│   ├── search.py
│   └── chat.py
└── README.md
```

## Configuração

1. Clone o repositório e entre na pasta do projeto.

2. Crie e ative um ambiente virtual:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

4. Crie o arquivo `.env` a partir do template e preencha os valores:

   ```bash
   cp .env.example .env
   ```

   Conteúdo esperado do `.env`:

   ```
   OPENAI_API_KEY=sua-chave-openai
   OPENAI_EMBEDDING_MODEL='text-embedding-3-small'
   DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
   PG_VECTOR_COLLECTION_NAME=mba_rag_documents
   PDF_PATH=document.pdf
   ```

   > A `DATABASE_URL` precisa usar o driver `postgresql+psycopg` (psycopg3), pois é o exigido pelo pacote `langchain-postgres`.

## Ordem de execução

### 1. Subir o banco de dados

```bash
docker compose up -d
```

Esse comando inicia o container `postgres_rag` (PostgreSQL 17 + pgvector) e executa automaticamente um container auxiliar que cria a extensão `vector` no banco `rag`.

Para conferir se o banco está saudável:

```bash
docker compose ps
```

### 2. Executar a ingestão do PDF

```bash
cd src
python ingest.py
```

O script faz o seguinte:

1. Lê o PDF apontado por `PDF_PATH`.
2. Divide o texto em chunks de **1000 caracteres** com **overlap de 150**.
3. Gera embeddings com `text-embedding-3-small`.
4. Persiste os vetores no Postgres na collection definida por `PG_VECTOR_COLLECTION_NAME`.

Cada execução **recria a collection do zero** (`pre_delete_collection=True`), garantindo idempotência — você pode rodar quantas vezes quiser sem duplicar dados.

Saída esperada:

```
Ingestão concluída: N chunks em 'mba_rag_documents'.
```

### 3. Rodar o chat (busca via CLI)

```bash
cd src
python chat.py
```

O chat:

1. Vetoriza a pergunta do usuário.
2. Busca os 10 chunks mais relevantes (`similarity_search_with_score(query, k=10)`).
3. Monta o prompt com o contexto recuperado.
4. Chama `gpt-5-nano` com instruções rígidas para responder **apenas com base no contexto**.

Para sair, digite `sair` (ou `exit`/`quit`) ou pressione `Ctrl+D`.

## Exemplo de interação

```
Chat RAG iniciado. Digite 'sair' para encerrar.

Faça sua pergunta: Qual o faturamento da Empresa SuperTechIABrazil?
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

Faça sua pergunta: Quantos clientes temos em 2024?
PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.

Faça sua pergunta: Qual é a capital da França?
PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## Notas

- Para encerrar e remover o banco (incluindo o volume com os dados):

  ```bash
  docker compose down -v
  ```

- O arquivo `.env` está no `.gitignore` — nunca comite a sua `OPENAI_API_KEY`.
- O modelo de LLM pode ser sobrescrito definindo `OPENAI_MODEL` no `.env` (default `gpt-5-nano`), útil caso queira trocar para outro modelo da OpenAI sem alterar o código.
