import hashlib
import os
import sys
from pathlib import Path

import psycopg

from banco import obter_banco
from chunking import gerar_chunks


# Durante o desenvolvimento, o indexar.py va ser executado muitas vezes: para testar, depois de mudar o tamanho dos trechos, ao adicionar PDFs novos e por ai vai. 
# Sem esse ID fixo, cada execução acrescenta os trechos de novo, duplicando os dados sempre.
# Iae vai causar problemas(Respostas piores), pois quando perguntarmos, o retriever vai buscar os "4" trechos mais parecidos e se tiver copia, vai justamente aparecer 4 vezes a mesma resposta.
# Banco sujo. Com os 104 PDFs, uma execução repetida multiplicaria milhares de linhas inúteis.
# Com o ID fixo, a segunda execução reconhece "esse trecho já existe" e só o substitui. continua com as mesmas linhas.
def id_do_chunk(doc):
    base = f"{doc.metadata['arquivo']}|{doc.metadata['pagina']}|{doc.page_content}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()

def apagar_arquivo(nome):
    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
    with psycopg.connect(url) as conn:
        conn.execute(
            "DELETE FROM langchain_pg_embedding WHERE cmetadata->>'arquivo' = %s",
            (nome,),
        )

def main(pasta):
    pdfs = sorted(Path(pasta).glob("*.pdf"))
    if not pdfs:
        print(f"Nenhum PDF em {pasta}")
        return

    banco = obter_banco()

    for pdf in pdfs:
        docs = gerar_chunks(pdf)
        apagar_arquivo(pdf.name)
        ids = [id_do_chunk(d) for d in docs]
        banco.add_documents(docs, ids=ids)
        print(f"{pdf.name}: {len(docs)} trechos gravados")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dados")