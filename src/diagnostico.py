import json
import sys
from pathlib import Path

from avaliar import norm
from buscar import buscar


def main():
    id_ = int(sys.argv[1])
    itens = json.loads(Path("avaliacao/perguntas.json").read_text(encoding="utf-8"))
    item = next(i for i in itens if i["id"] == id_)

    print(f"#{id_} {item['pergunta']}\n")
    resultados = buscar(item["pergunta"], k=30)
    print(f"{len(resultados)} trechos ranqueados (1 = mais próximo)\n")

    for exigencia in item["evidencia_nos_trechos"]:
        alternativas = exigencia if isinstance(exigencia, list) else [exigencia]
        print(f"Procurando: {alternativas}")
        achou = False
        for pos, (doc, dist) in enumerate(resultados, start=1):
            if any(norm(a) in norm(doc.page_content) for a in alternativas):
                achou = True
                inicio = doc.page_content[:90].replace("\n", " ")
                print(f"  posição {pos:>2} | dist {dist:.3f} | p. {doc.metadata['pagina']} | {inicio}...")
        if not achou:
            print("  NÃO está em nenhum trecho do banco (problema de extração ou de chunking)")
        print()

    print("Os 8 primeiros do ranking:")
    for pos, (doc, dist) in enumerate(resultados[:8], start=1):
        inicio = doc.page_content[:90].replace("\n", " ")
        print(f"  {pos:>2} | dist {dist:.3f} | p. {doc.metadata['pagina']} | {inicio}...")


if __name__ == "__main__":
    main()