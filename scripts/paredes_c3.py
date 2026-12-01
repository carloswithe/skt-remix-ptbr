"""Paredes dos mapas do Capítulo 3, descritas à mão em dados/paredes_c3.txt.

Cada mapa começa com o código e segue com uma forma por linha, em quadrados de 5 pés:
    w x,y x,y ...      parede aberta
    p x,y x,y ...      parede fechada (contorno)
    r x1,y1 x2,y2 [nsew]   retângulo; as letras põem uma porta no meio daquele lado
    c x,y raio         obstáculo redondo (rocha, tronco, pilar)
    d x,y x,y          porta
    t x,y x,y ...      parede de terreno (parapeito, borda baixa)
    a limite [buraco]  traçado automático de caverna pela claridade

Uso:
    python scripts/paredes_c3.py folha saida.jpg C3-001 C3-002 ...   # mapas numerados
    python scripts/paredes_c3.py gerar                                # grava dados/paredes/C3-*.yaml
    python scripts/paredes_c3.py previa saida.jpg C3-001 ...
"""
import math
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
MAPAS = RAIZ / "modulo" / "skt-remix-ptbr" / "assets" / "maps" / "c3"
TEXTO = RAIZ / "dados" / "paredes_c3.txt"
CORES = {"parede": (255, 20, 20), "porta": (0, 90, 255), "terreno": (255, 150, 0)}
LADO = 960
Image.MAX_IMAGE_PIXELS = 120_000_000


def imagem(codigo: str) -> Path:
    """Mapas C3 ficam em maps/c3; os dos arcos (D-xx), em maps/dragoes; os do Remix (R-xx), em maps/remix."""
    onde = MAPAS.parent / {"D-": "dragoes", "R-": "remix"}.get(codigo[:2], "c3")
    return next(onde.glob(f"{codigo.lower()}-*.webp"))


# arcos: mapas com paredes (os de parede baixa, D-04, D-09 e D-11, ficam de fora)
DRAGOES = [f"D-{i:02d}" for i in range(1, 19) if i not in (4, 9, 11)]
REMIX = ["R-01", "R-02", "R-03"]


def alvos() -> list[str]:
    """Mapas que pedem paredes (coluna Paredes M ou A), na ordem das folhas."""
    import mapas_c3
    doc01 = (RAIZ / "entrada" / "docs" / "01-estrutura-modulo.md").read_text(encoding="utf-8")
    return [m["codigo"] for m in mapas_c3.tabela(doc01) if m["paredes"] != "B"]


def disposicao(codigos: list[str]) -> dict[str, tuple[float, float, float]]:
    """Posição de cada mapa na folha: (x do canto, y do canto, pixels por quadrado)."""
    medidas = []
    for codigo in codigos:
        with Image.open(imagem(codigo)) as im:
            colunas, linhas = im.width // 100, im.height // 100
        q = LADO / max(colunas, linhas)
        medidas.append((codigo, round(colunas * q), round(linhas * q), q))
    larg, alt = max(m[1] for m in medidas) + 30, max(m[2] for m in medidas) + 42
    return {codigo: ((i % 2) * (larg + 8) + 30, (i // 2) * (alt + 8) + 42, q)
            for i, (codigo, _, _, q) in enumerate(medidas)}


def automatico(codigo: str, limite: float, buraco: float = 4) -> list:
    """Cavernas: o chão é o que for mais claro que 'limite' (L de 0 a 255); contorna o chão."""
    import cv2
    import numpy as np
    px = 20
    with Image.open(imagem(codigo)) as im:
        colunas, linhas = im.width // 100, im.height // 100
        peq = np.array(im.convert("RGB").resize((colunas * px, linhas * px), Image.Resampling.LANCZOS))
    claro = cv2.cvtColor(cv2.medianBlur(peq, 9), cv2.COLOR_RGB2LAB)[:, :, 0]
    mascara = (claro > limite).astype(np.uint8) * 255
    nucleo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mascara = cv2.morphologyEx(cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, nucleo), cv2.MORPH_OPEN, nucleo)
    for alvo, minimo in ((mascara, 8), (cv2.bitwise_not(mascara), buraco)):
        _, rotulos, estat, _ = cv2.connectedComponentsWithStats(alvo, connectivity=4)
        pequenos = np.isin(rotulos, [i for i in range(1, len(estat)) if estat[i, cv2.CC_STAT_AREA] < minimo * px * px])
        mascara[pequenos & (alvo > 0)] = 0 if alvo is mascara else 255
    contornos, _ = cv2.findContours(mascara, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    saida = []
    for c in contornos:
        pontos = [(float(x) / px, float(y) / px) for x, y in cv2.approxPolyDP(c, px * 0.25, True)[:, 0, :]]
        pontos.append(pontos[0])
        trecho = [pontos[0]]
        for a, b in zip(pontos, pontos[1:]):
            borda = any((a[i] <= 0.15 and b[i] <= 0.15) or (a[i] >= m - 0.2 and b[i] >= m - 0.2)
                        for i, m in enumerate((colunas, linhas)))
            if borda:
                if len(trecho) > 1:
                    saida.append(("parede", trecho))
                trecho = [b]
            else:
                trecho.append(b)
        if len(trecho) > 1:
            saida.append(("parede", trecho))
    return saida


def ler() -> dict[str, list[tuple[str, list]]]:
    """'@ n fator' faz os pontos seguintes valerem como pixels da folha n vista reduzida por 'fator'.
    '@ q N' faz valerem como pixels de um mapa visto a N pixels por quadrado."""
    saida, atual, folha_n, lugares, codigo = {}, None, None, {}, None
    for n, linha in enumerate(TEXTO.read_text(encoding="utf-8").splitlines(), 1):
        linha = linha.split("#")[0].strip()
        if not linha:
            continue
        if linha.startswith("@"):
            _, numero, fator = linha.split()
            if numero == "q":      # '@ q N': pontos em pixels do próprio mapa, a N pixels por quadrado
                folha_n, lugares = 1 / float(fator), defaultdict(lambda: (0, 0, 1))
                continue
            todos = {"D": DRAGOES, "R": REMIX}.get(numero[0]) or alvos()
            numero = numero.lstrip("DR")
            inicio = (int(numero) - 1) * 4
            lugares = disposicao(todos[inicio:inicio + 4])
            folha_n = float(fator)
            continue
        if linha.startswith(("C3-", "D-", "R-")):
            codigo = linha
            atual = saida.setdefault(linha, [])
            continue
        tipo, *partes = linha.split()
        if tipo == "a":
            atual.extend(automatico(codigo, *(float(v) for v in partes)))
            continue
        try:
            pontos = [tuple(float(v) for v in p.split(",")) for p in partes if "," in p]
            raio_extra = None
            if folha_n:
                x0, y0, q = lugares[codigo]
                pontos = [((x * folha_n - x0) / q, (y * folha_n - y0) / q) for x, y in pontos]
                if tipo == "c":
                    raio_extra = float(partes[1]) * folha_n / q
            if tipo == "w":
                atual.append(("parede", pontos))
            elif tipo == "p":
                atual.append(("parede", pontos + pontos[:1]))
            elif tipo == "t":
                atual.append(("terreno", pontos))
            elif tipo == "d":
                atual.append(("porta", pontos))
            elif tipo == "c":
                (x, y), raio = pontos[0], raio_extra or float(partes[1])
                lados = 8 if raio < 2.5 else 12
                atual.append(("parede", [(x + raio * math.cos(2 * math.pi * i / lados),
                                          y + raio * math.sin(2 * math.pi * i / lados)) for i in range(lados + 1)]))
            elif tipo == "r":
                atual.extend(retangulo(*pontos[:2], partes[2] if len(partes) > 2 else ""))
            else:
                raise ValueError("forma desconhecida")
        except (ValueError, IndexError, AttributeError) as e:
            raise ValueError(f"{TEXTO.name} linha {n}: {linha!r}: {e}") from e
    return saida


def retangulo(a, b, portas: str) -> list:
    (x1, y1), (x2, y2) = a, b
    lados = {"n": ((x1, y1), (x2, y1)), "e": ((x2, y1), (x2, y2)), "s": ((x2, y2), (x1, y2)),
             "w": ((x1, y2), (x1, y1))}
    saida = []
    for letra, (p, q) in lados.items():
        comprimento = math.dist(p, q)
        if letra not in portas or comprimento <= 2:
            saida.append(("parede", [p, q]))
            continue
        em = lambda f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
        i, j = em(0.5 - 1 / comprimento), em(0.5 + 1 / comprimento)
        saida += [("parede", [p, i]), ("porta", [i, j]), ("parede", [j, q])]
    return saida


def prender(codigo: str, ponto) -> tuple[float, float]:
    with Image.open(imagem(codigo)) as im:
        colunas, linhas = im.width // 100, im.height // 100
    return min(max(ponto[0], 0), colunas), min(max(ponto[1], 0), linhas)


def gerar() -> None:
    dados = ler()
    for codigo, formas in dados.items():
        linhas = ["# Gerado por scripts/paredes_c3.py; coordenadas em quadrados.", f"code: {codigo}", "niveis:",
                  "  terreo:", "    paredes:" if formas else "    paredes: []"]
        for tipo, pontos in formas:
            caminho = ", ".join(f"[{round(x, 2):g}, {round(y, 2):g}]" for x, y in (prender(codigo, p) for p in pontos))
            linhas.append(f"      - {{tipo: {tipo}, caminho: [{caminho}]}}")
        (RAIZ / "dados" / "paredes" / f"{codigo}.yaml").write_text("\n".join(linhas) + "\n", encoding="utf-8",
                                                                   newline="\n")
    print(f"{len(dados)} mapas com paredes")


def folha(saida: str, codigos: list[str], desenhar_paredes: bool) -> None:
    dados = ler() if desenhar_paredes else {}
    fonte = ImageFont.load_default(size=17)
    quadros = []
    for codigo in codigos:
        im = Image.open(imagem(codigo)).convert("RGB")
        colunas, linhas = im.width // 100, im.height // 100
        q = LADO / max(colunas, linhas)
        im = im.resize((round(colunas * q), round(linhas * q)), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im, "RGBA")
        if desenhar_paredes:
            for tipo, pontos in dados.get(codigo, []):
                d.line([(x * q, y * q) for x, y in pontos], fill=CORES[tipo], width=3)
        else:
            for x in range(0, colunas + 1, 2):
                d.line([(x * q, 0), (x * q, im.height)], fill=(255, 255, 255, 90 if x % 10 == 0 else 38))
            for y in range(0, linhas + 1, 2):
                d.line([(0, y * q), (im.width, y * q)], fill=(255, 255, 255, 90 if y % 10 == 0 else 38))
        tela = Image.new("RGB", (im.width + 30, im.height + 42), (255, 255, 255))
        tela.paste(im, (30, 42))
        d = ImageDraw.Draw(tela)
        d.text((4, 2), codigo, font=fonte, fill=(200, 0, 0))
        for x in range(0, colunas + 1, 4):
            d.text((30 + x * q - 8, 22), str(x), font=fonte, fill=(0, 0, 0))
        for y in range(0, linhas + 1, 4):
            d.text((3, 42 + y * q - 9), str(y), font=fonte, fill=(0, 0, 0))
        quadros.append(tela)
    larg, alt = max(t.width for t in quadros), max(t.height for t in quadros)
    colunas = 2 if len(quadros) > 1 else 1
    geral = Image.new("RGB", (colunas * (larg + 8), math.ceil(len(quadros) / colunas) * (alt + 8)), (90, 90, 90))
    for i, t in enumerate(quadros):
        geral.paste(t, ((i % colunas) * (larg + 8), (i // colunas) * (alt + 8)))
    geral.save(saida, quality=86)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    acao = sys.argv[1]
    if acao == "gerar":
        gerar()
    elif acao in ("folha", "previa"):
        folha(sys.argv[2], sys.argv[3:], acao == "previa")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
