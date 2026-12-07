import re
import sys
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from extrair import extrair

MINIMO = 40
TAMANHO = 800
SOBREPOSICAO = 120
PADRAO_PROCESSO = re.compile(r"\d{5}\.\d{6}/\d{4}-\d{2}")


def gerar_chunks(caminho, tamanho=TAMANHO, sobreposicao=SOBREPOSICAO):
    caminho = Path(caminho)
    paginas = extrair(caminho)
    texto_total = " ".join(t for _, t in paginas)
    achado = PADRAO_PROCESSO.search(texto_total)
    processo = achado.group(0) if achado else None

    divisor = RecursiveCharacterTextSplitter(
        chunk_size=tamanho,
        chunk_overlap=sobreposicao,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []
    for numero, texto in paginas:
        if len(texto) < 100:
            continue
        for parte in divisor.split_text(texto):
            if len(parte.strip()) < MINIMO:
                continue
            chunks.append(
                Document(
                    page_content=parte,
                    metadata={"arquivo": caminho.name, "pagina": numero, "processo": processo},
                )
            )
    return chunks


if __name__ == "__main__":
    docs = gerar_chunks(sys.argv[1])
    print(f"{len(docs)} chunks")
    tamanhos = [len(d.page_content) for d in docs]
    print(f"tamanho min/medio/max: {min(tamanhos)}/{sum(tamanhos)//len(tamanhos)}/{max(tamanhos)}")
    for d in docs[:3]:
        print("---", d.metadata)
        print(d.page_content)