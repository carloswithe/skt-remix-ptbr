"""Recorte redondo, com o mesmo aro dos nomeados, para os tokens gerados a partir do documento 02.

Parte sempre da imagem original em entrada/arte-gerada, então pode rodar quantas vezes for preciso.
Rodar depois de importar_arte.py, que devolve os tokens quadrados (documento 05, seção 8).
Os códigos N ficam com substituir_nomeados.py.

Uso:
    python scripts/recortar_tokens.py             só mostra e grava previa/tokens-02.png
    python scripts/recortar_tokens.py --aplicar   grava os tokens redondos no módulo
"""
import argparse
import sys

from PIL import Image

from importar_arte import GERADA, MODULO, RAIZ, entradas
from substituir_nomeados import folha, montar, salvar

ARO = "#8A8062"


def alvos() -> list[tuple]:
    fontes = {p.stem: p for p in GERADA.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")}
    saida = []
    for e in entradas():
        destino = MODULO / e["arquivo"]
        if e["codigo"].startswith("N") or destino.parent.name != "tokens":
            continue
        saida.append((e["codigo"], fontes.get(destino.stem), destino))
    return saida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()

    pares, faltam = [], []
    for codigo, origem, destino in alvos():
        if not origem or not destino.is_file():
            faltam.append(codigo)
            continue
        with Image.open(destino) as atual:
            lado = max(atual.size)
        antes = Image.open(origem).convert("RGBA")
        depois = montar(origem, lado, aro=ARO)
        pares.append((f"{codigo} {destino.name}", antes, depois))
        if a.aplicar:
            salvar(depois, destino)
        print(f"{'recortado' if a.aplicar else 'recortaria'}  {destino.name} {lado}x{lado}")

    folha(pares, RAIZ / "previa" / "tokens-02.png")
    print(f"\n{len(pares)} token(s) " + ("recortado(s)" if a.aplicar else "a recortar (simulação)"))
    print(f"Sem original ou sem importar ({len(faltam)}): {', '.join(faltam) or 'nenhum'}")


if __name__ == "__main__":
    main()
