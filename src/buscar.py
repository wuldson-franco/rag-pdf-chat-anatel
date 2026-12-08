import sys

from banco import obter_banco

def buscar(pergunta, k=4):
    banco = obter_banco()
    return banco.similarity_search_with_score(pergunta, k=k)

if __name__ == "__main__":
    pergunta = " ".join(sys.argv[1:])
    if not pergunta:
        print('Uso: python src/buscar.py "sua pergunta"')
        sys.exit(1)

    for doc, distancia in buscar(pergunta):
        m = doc.metadata
        print(f"[distância {distancia:.3f}] {m['arquivo']} | página {m['pagina']} | processo {m['processo']}")
        print(doc.page_content[:400].replace("\n", " "))
        print()