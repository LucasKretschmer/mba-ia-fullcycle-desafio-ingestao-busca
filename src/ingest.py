import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_core.documents import Document

load_dotenv()

PDF_PATH = os.getenv("PDF_PATH")
DATABASE_URL = os.getenv("DATABASE_URL")
COLLECTION_NAME = os.getenv("PG_VECTOR_COLLECTION_NAME")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

def ingest_pdf():
    if not PDF_PATH:
        raise RuntimeError("PDF_PATH não definido no .env")
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL não definido no .env")
    if not COLLECTION_NAME:
        raise RuntimeError("PG_VECTOR_COLLECTION_NAME não definido no .env")

    pdf_file = Path(PDF_PATH) if Path(PDF_PATH).is_absolute() else Path(__file__).parent.parent / PDF_PATH

    if not pdf_file.exists():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {pdf_file}")

    docs = PyPDFLoader(str(pdf_file)).load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        add_start_index=False,
    )
    chunks = splitter.split_documents(docs)

    enriched = [
        Document(
            page_content=chunk.page_content,
            metadata={k: v for k, v in chunk.metadata.items() if v not in ("", None)},
        )
        for chunk in chunks
    ]

    ids = [f"doc-{i}" for i in range(len(enriched))]

    embeddings = OpenAIEmbeddings(model=OPENAI_EMBEDDING_MODEL)

    store = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=DATABASE_URL,
        use_jsonb=True,
        pre_delete_collection=True,
    )

    store.add_documents(documents=enriched, ids=ids)

    print(f"Ingestão concluída: {len(enriched)} chunks em '{COLLECTION_NAME}'.")


if __name__ == "__main__":
    ingest_pdf()