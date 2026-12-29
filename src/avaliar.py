import argparse
import json
import os
import re
import time
from pathlib import Path

from buscar import buscar
from responder import responder


def norm(texto):
    texto = texto.replace("\ufb01", "fi").replace("\ufb02", "fl")
    return re.sub(r"\s+", "", texto).lower()


def contem(texto, exigencias):
    t = norm(texto)
    for exigencia in exigencias:
        alternativas = exigencia if isinstance(exigencia, list) else [exigencia]
        if not any(norm(a) in t for a in alternativas):
            return False
    return True


def avaliar_pergunta(item, k, so_busca):
    inicio = time.time()
    resposta = None
    if so_busca:
        resultados = buscar(item["pergunta"], k=k)
    else:
        resposta, resultados = responder(item["pergunta"], k=k)

    trechos = "\n".join(doc.page_content for doc, _ in resultados)
    recusa = item["tipo"] == "recusa"

    busca_ok = None if recusa else contem(trechos, item["evidencia_nos_trechos"])

    if resposta is None:
        resposta_ok = None
    elif recusa:
        resposta_ok = "nãoencontrei" in norm(resposta)
    else:
        resposta_ok = contem(resposta, item["resposta_deve_conter"])

    return {
        "id": item["id"],
        "tipo": item["tipo"],
        "pergunta": item["pergunta"],
        "esperado": item["resposta_esperada"],
        "resposta": resposta,
        "busca_ok": busca_ok,
        "resposta_ok": resposta_ok,
        "segundos": round(time.time() - inicio, 1),
    }


def marca(valor):
    return "-" if valor is None else ("OK" if valor else "X")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--so-busca", action="store_true", help="mede só a busca, sem chamar o LLM")
    ap.add_argument("--ids", help="ids separados por vírgula, ex.: 1,8,21")
    ap.add_argument("--perguntas", default="avaliacao/perguntas.json")
    args = ap.parse_args()

    itens = json.loads(Path(args.perguntas).read_text(encoding="utf-8"))
    if args.ids:
        ids = {int(i) for i in args.ids.split(",")}
        itens = [i for i in itens if i["id"] in ids]

    provedor = os.getenv("LLM_PROVEDOR", "claude")
    modelo = os.getenv("LLM_MODELO") or "(padrão)"
    rotulo = "so-busca" if args.so_busca else f"{provedor}"
    print(f"k={args.k} | {'só busca' if args.so_busca else f'LLM={provedor} modelo={modelo}'} | {len(itens)} perguntas\n")

    resultados = []
    for item in itens:
        try:
            r = avaliar_pergunta(item, args.k, args.so_busca)
        except Exception as e:
            r = {"id": item["id"], "tipo": item["tipo"], "pergunta": item["pergunta"],
                 "esperado": item["resposta_esperada"], "resposta": f"ERRO: {e}",
                 "busca_ok": False, "resposta_ok": False, "segundos": 0}
        resultados.append(r)
        print(f"#{r['id']:>2} {r['tipo']:<7} busca={marca(r['busca_ok']):<2} resposta={marca(r['resposta_ok']):<2} ({r['segundos']}s)")

    com_busca = [r for r in resultados if r["busca_ok"] is not None]
    com_resp = [r for r in resultados if r["resposta_ok"] is not None]
    print("\n=== RESUMO ===")
    print(f"Busca:    {sum(r['busca_ok'] for r in com_busca)}/{len(com_busca)}")
    if com_resp:
        print(f"Resposta: {sum(r['resposta_ok'] for r in com_resp)}/{len(com_resp)}")

    falhas = [r for r in resultados if r["busca_ok"] is False or r["resposta_ok"] is False]
    if falhas:
        print("\n=== ERROS ===")
        for r in falhas:
            print(f"\n#{r['id']} [{r['tipo']}] {r['pergunta']}")
            print(f"  esperado: {r['esperado']}")
            if r["resposta"]:
                print(f"  obtido:   {r['resposta'][:300]}")
            print(f"  busca={marca(r['busca_ok'])} resposta={marca(r['resposta_ok'])}")

    saida = Path("avaliacao/resultados")
    saida.mkdir(parents=True, exist_ok=True)
    arquivo = saida / f"{rotulo}_k{args.k}.json"
    arquivo.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSalvo em {arquivo}")


if __name__ == "__main__":
    main()