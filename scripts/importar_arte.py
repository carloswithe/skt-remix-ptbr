"""Importa a arte gerada para o módulo, usando os arquivos 02 e 04 como lista.

Lê as linhas "Arquivo" e "Final" de cada entrada, acha a imagem em entrada/arte-gerada
pelo nome base, recorta ao centro na proporção certa, redimensiona e grava em webp.

Uso:
    python scripts/importar_arte.py
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
DOC02 = RAIZ / "entrada" / "docs" / "02-prompts-imagens.md"
DOC04 = RAIZ / "entrada" / "docs" / "04-pacote-nomeados.md"     # nomeados (códigos N)
GERADA = RAIZ / "entrada" / "arte-gerada"
MODULO = RAIZ / "modulo" / "skt-remix-ptbr"

Image.MAX_IMAGE_PIXELS = 120_000_000


def entradas() -> list[dict]:
    texto = DOC02.read_text(encoding="utf-8")
    if DOC04.is_file():
        texto += "\n" + DOC04.read_text(encoding="utf-8")
    saida = []
    for bloco in re.split(r"^#### ", texto, flags=re.M)[1:]:
        codigo = bloco.split()[0]
        arquivo = re.search(r"^- Arquivo: `([^`]+)`", bloco, re.M)
        final = re.search(r"Final: (?:(\d+)x(\d+)|lado maior (\d+))", bloco)
        if not final:
            final = re.search(r"\(final (\d+)x(\d+)()", bloco)
        if arquivo and final:
            saida.append({"codigo": codigo, "arquivo": arquivo.group(1),
                          "tamanho": (int(final.group(1)), int(final.group(2))) if final.group(1) else None,
                          "lado": int(final.group(3)) if final.group(3) else None})
    return saida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    fontes = {p.stem: p for p in GERADA.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")}
    todas = entradas()
    feitas, usadas = 0, set()
    for e in todas:
        destino = MODULO / e["arquivo"]
        origem = fontes.get(destino.stem)
        if not origem:
            continue
        usadas.add(destino.stem)
        im = Image.open(origem).convert("RGB")
        if e["tamanho"]:
            im = ImageOps.fit(im, e["tamanho"], Image.Resampling.LANCZOS)
        else:
            im.thumbnail((e["lado"], e["lado"]), Image.Resampling.LANCZOS)
        destino.parent.mkdir(parents=True, exist_ok=True)
        im.save(destino, "WEBP", quality=90)
        if e["codigo"].startswith(("C3-", "D-", "R-")):
            mini = im.copy()
            mini.thumbnail((400, 400))
            mini.save(MODULO / "assets" / "thumbs" / f"{e['codigo'].lower()}.webp", "WEBP", quality=80)
        feitas += 1
        print(f"{e['codigo']}: {e['arquivo']} {im.size[0]}x{im.size[1]}")
    sobras = sorted(set(fontes) - usadas)
    if sobras:
        print("sem entrada no arquivo 02:", ", ".join(sobras))
    print(f"{feitas} importadas, {len(todas) - feitas} entradas do arquivo 02 ainda sem imagem")


if __name__ == "__main__":
    main()
