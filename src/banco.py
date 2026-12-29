import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector

load_dotenv()

COLECAO = "anatel_pado"


@lru_cache(maxsize=1)
def obter_banco():
    embeddings = HuggingFaceEmbeddings(
        model_name="BAAI/bge-m3",
        encode_kwargs={"normalize_embeddings": True},
    )
    return PGVector(
        embeddings=embeddings,
        collection_name=COLECAO,
        connection=os.environ["DATABASE_URL"],
        embedding_length=1024,
    )