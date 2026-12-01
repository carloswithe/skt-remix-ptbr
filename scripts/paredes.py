"""Paredes, portas e luzes (seção 9 das instruções). Coordenadas em quadrados da grade.

Uso:
    python scripts/paredes.py coordenadas S1-02 [--nivel terreo] [--caixa x1 y1 x2 y2]
    python scripts/paredes.py previa S1-02
    python scripts/paredes.py reimportar S1-02    # traz as correções de entrada/modelo/ajustes/S1-02.json
    python scripts/paredes.py converter           # monta de novo todas as cenas (o mesmo que montar.py)

Dados em dados/paredes/<codigo>.yaml. A conversão para documentos do Foundry é feita
por scripts/montar.py, com os construtores de documentos.py.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import ajustes
import yaml
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "modulo" / "skt-remix-ptbr" / "assets"
SAIDA = RAIZ / "previa" / "paredes"
CORES = {"parede": (255, 30, 30), "porta": (30, 90, 255), "porta_trancada": (0, 30, 140),
         "porta_secreta": (170, 0, 200), "janela": (0, 220, 220), "terreno": (255, 140, 0),
         "invisivel": (255, 255, 255), "cortina": (0, 160, 0)}

Image.MAX_IMAGE_PIXELS = 120_000_000


def mapa(codigo: str) -> dict:
    return yaml.safe_load((RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))[codigo]["cena"]


def dados(codigo: str) -> dict:
    caminho = RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def imagem(codigo: str, nivel: str | None) -> tuple[Image.Image, int, dict]:
    cena = mapa(codigo)
    info = next(n for n in cena["niveis"] if nivel in (None, n["slug"]))
    return Image.open(ASSETS / info["arquivo"]).convert("RGB"), cena["quadrado"], info


def recorte(im, q: int, caixa, largura: int):
    x1, y1, x2, y2 = caixa
    escala = largura / ((x2 - x1) * q)
    parte = im.resize((largura, round((y2 - y1) * q * escala)), Image.Resampling.LANCZOS,
                      box=(x1 * q, y1 * q, x2 * q, y2 * q))
    return parte, q * escala


def numerar(parte, passo_px: float, caixa, cada: int):
    x1, y1, x2, y2 = caixa
    tela = Image.new("RGB", (parte.width + 40, parte.height + 28), (255, 255, 255))
    tela.paste(parte, (40, 28))
    d = ImageDraw.Draw(tela, "RGBA")
    fonte = ImageFont.load_default(size=15)
    for x in range(x1, x2 + 1):
        px = 40 + (x - x1) * passo_px
        forte = x % cada == 0
        d.line([(px, 28), (px, tela.height)], fill=(255, 0, 200, 150 if forte else 60), width=1)
        if forte:
            d.text((px - 7, 6), str(x), font=fonte, fill=(0, 0, 0))
    for y in range(y1, y2 + 1):
        py = 28 + (y - y1) * passo_px
        forte = y % cada == 0
        d.line([(40, py), (tela.width, py)], fill=(255, 0, 200, 150 if forte else 60), width=1)
        if forte:
            d.text((8, py - 8), str(y), font=fonte, fill=(0, 0, 0))
    return tela


def coordenadas(codigo: str, nivel: str | None, caixa, largura: int, cada: int, nome: str | None) -> Path:
    im, q, info = imagem(codigo, nivel)
    caixa = caixa or [0, 0, im.width // q, im.height // q]
    parte, passo = recorte(im, q, caixa, largura)
    SAIDA.mkdir(parents=True, exist_ok=True)
    saida = SAIDA / f"{codigo}-coord-{nome or info['slug']}.jpg"
    numerar(parte, passo, caixa, cada).save(saida, quality=88)
    return saida


def previa(codigo: str, caixa=None, largura: int = 1500, nome: str | None = None) -> list[Path]:
    saidas = []
    for slug, nivel in dados(codigo)["niveis"].items():
        im, q, _ = imagem(codigo, slug)
        d = ImageDraw.Draw(im)
        espessura = max(5, q // 12)
        for p in nivel.get("paredes", []):
            pontos = [(x * q, y * q) for x, y in p["caminho"]]
            d.line(pontos, fill=CORES[p["tipo"]], width=espessura, joint="curve")
            for x, y in pontos:
                d.ellipse([x - espessura / 2, y - espessura / 2, x + espessura / 2, y + espessura / 2], fill=(20, 20, 20))
        for luz in nivel.get("luzes", []):
            x, y = (v * q for v in luz["em"])
            r = q * 0.35
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 230, 0), outline=(0, 0, 0), width=3)
        area = caixa or [0, 0, im.width // q, im.height // q]
        parte, passo = recorte(im, q, area, largura)
        SAIDA.mkdir(parents=True, exist_ok=True)
        saida = SAIDA / f"{codigo}-{nome or slug}.jpg"
        numerar(parte, passo, area, 5).save(saida, quality=88)
        saidas.append(saida)
    return saidas


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("acao", choices=["coordenadas", "previa", "reimportar", "converter"])
    ap.add_argument("codigo", nargs="?")
    ap.add_argument("--nivel")
    ap.add_argument("--caixa", nargs=4, type=int)
    ap.add_argument("--largura", type=int, default=1500)
    ap.add_argument("--cada", type=int, default=1)
    ap.add_argument("--nome")
    a = ap.parse_args()
    if a.acao == "converter":
        subprocess.run([sys.executable, str(RAIZ / "scripts" / "montar.py")], check=True)
        return
    if not a.codigo:
        ap.error("informe o código da cena")
    if a.acao == "reimportar":
        ajustes.reimportar(a.codigo)
    elif a.acao == "coordenadas":
        print(coordenadas(a.codigo, a.nivel, a.caixa, a.largura, a.cada, a.nome).relative_to(RAIZ))
    else:
        for s in previa(a.codigo, a.caixa, a.largura, a.nome):
            print(s.relative_to(RAIZ))


if __name__ == "__main__":
    main()
