import os

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector

load_dotenv()

COLECAO = "anatel_pado"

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