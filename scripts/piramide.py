"""Redesenha os mapas da pirâmide (documento 03, seção 11) e gera as paredes do mesmo dado.

Entrada: dados/piramide.yaml e as texturas Z-17 (arenito) e Z-18 (areia).
Saídas: assets/maps/piramide/p-0N-*.webp, dados/paredes/P-0N.yaml e previa/piramide-P-0N.jpg.

Uso:
    python scripts/piramide.py
"""
import random
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "modulo" / "skt-remix-ptbr" / "assets" / "maps" / "piramide"
ARQUIVOS = {"P-01": "p-01-dorsnarg-terreo.webp", "P-02": "p-02-dorsnarg-ritual.webp"}
ORIGEM, LADO = (51, 98), 1505          # o desenho na página renderizada
PEDRA, BORDA, OURO = (58, 46, 38), (28, 20, 16), (196, 154, 74)


def escala(cfg: dict) -> float:
    return cfg["quadrados"] * cfg["px"] / LADO


def ponto(cfg: dict, x: float, y: float) -> tuple[int, int]:
    f = escala(cfg)
    return round((x - ORIGEM[0]) * f), round((y - ORIGEM[1]) * f)


def caixa(cfg: dict, c) -> list[int]:
    return [*ponto(cfg, c[0], c[1]), *ponto(cfg, c[2], c[3])]


def ladrilhar(textura: Image.Image, lado: int, ladrilho: int, brilho: float = 1.0) -> Image.Image:
    peca = textura.resize((ladrilho, ladrilho), Image.Resampling.LANCZOS)
    if brilho != 1.0:
        peca = ImageEnhance.Brightness(peca).enhance(brilho)
    tela = Image.new("RGB", (lado, lado))
    for y in range(0, lado, ladrilho):
        for x in range(0, lado, ladrilho):
            # espelha em xadrez para a emenda não aparecer
            p = peca.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if (x // ladrilho) % 2 else peca
            tela.paste(p.transpose(Image.Transpose.FLIP_TOP_BOTTOM) if (y // ladrilho) % 2 else p, (x, y))
    return tela


def colar(tela: Image.Image, fundo: Image.Image, area: list[int]) -> None:
    tela.paste(fundo.crop(area), area[:2])


def cortar_vaos(parede, portas) -> list[tuple]:
    """Divide uma parede horizontal ou vertical nos vãos das portas."""
    x1, y1, x2, y2 = parede
    eixo = 0 if y1 == y2 else 1
    fixo = y1 if eixo == 0 else x1
    ini, fim = sorted((x1, x2) if eixo == 0 else (y1, y2))
    vaos = sorted(sorted((p[0], p[2]) if eixo == 0 else (p[1], p[3])) for p in portas
                  if (p[1] == p[3] == fixo if eixo == 0 else p[0] == p[2] == fixo))
    trechos, atual = [], ini
    for a, b in vaos:
        if b <= ini or a >= fim:
            continue
        if a > atual:
            trechos.append((atual, a))
        atual = max(atual, b)
    if atual < fim:
        trechos.append((atual, fim))
    return [(a, fixo, b, fixo) if eixo == 0 else (fixo, a, fixo, b) for a, b in trechos]


def objeto(d: ImageDraw.ImageDraw, tipo: str, c: list[int], q: int) -> None:
    x1, y1, x2, y2 = c
    esp = max(3, q // 10)
    sombra = [x1 + esp * 2, y1 + esp * 2, x2 + esp * 2, y2 + esp * 2]
    redondo = tipo in ("pilar", "braseiro", "fonte", "poco_azul")
    (d.ellipse if redondo else d.rectangle)(sombra, fill=(20, 12, 8, 90))
    if tipo == "pilar":
        d.ellipse(c, fill=(120, 96, 70), outline=BORDA, width=esp)
        d.ellipse([x1 + (x2 - x1) // 4, y1 + (y2 - y1) // 4, x2 - (x2 - x1) // 4, y2 - (y2 - y1) // 4],
                  outline=(170, 140, 100), width=esp)
    elif tipo == "braseiro":
        d.ellipse(c, fill=(70, 50, 30), outline=OURO, width=esp * 2)
        m = min(x2 - x1, y2 - y1) // 5
        d.ellipse([x1 + m, y1 + m, x2 - m, y2 - m], fill=(235, 120, 30))
        d.ellipse([x1 + m * 2, y1 + m * 2, x2 - m * 2, y2 - m * 2], fill=(255, 214, 90))
    elif tipo in ("fonte", "poco_azul"):
        d.ellipse(c, fill=(150, 130, 100), outline=BORDA, width=esp)
        m = min(x2 - x1, y2 - y1) // 7
        d.ellipse([x1 + m, y1 + m, x2 - m, y2 - m], fill=(60, 140, 170), outline=(150, 210, 220), width=esp)
    elif tipo == "poco":
        d.rectangle(c, fill=(12, 9, 8), outline=(110, 90, 66), width=esp * 3)
    elif tipo in ("sarcofago", "caixao"):
        cor = (178, 138, 62) if tipo == "sarcofago" else (118, 122, 130)
        d.rounded_rectangle(c, radius=q // 2, fill=cor, outline=BORDA, width=esp)
        d.rounded_rectangle([x1 + esp * 2, y1 + esp * 2, x2 - esp * 2, y2 - esp * 2], radius=q // 3,
                            outline=(236, 206, 128) if tipo == "sarcofago" else (180, 186, 196), width=esp)
    elif tipo == "escada":
        d.rectangle(c, fill=(160, 140, 112), outline=BORDA, width=esp)
        passos = 8
        for i in range(1, passos):
            y = y1 + (y2 - y1) * i // passos
            d.line([x1, y, x2, y], fill=(70, 56, 42), width=esp)
    elif tipo == "cama":
        d.rectangle(c, fill=(132, 58, 44), outline=BORDA, width=esp)
        deitada = (x2 - x1) > (y2 - y1)
        d.rectangle([x1, y1, x1 + (x2 - x1) // 4, y2] if deitada else [x1, y1, x2, y1 + (y2 - y1) // 4],
                    fill=(224, 208, 176), outline=BORDA, width=esp)
    elif tipo == "tapete":
        d.rectangle(c, fill=(70, 52, 112), outline=OURO, width=esp * 2)
    elif tipo == "altar":
        d.rectangle(c, fill=(108, 100, 92), outline=BORDA, width=esp)
        d.rectangle([x1 + esp * 3, y1 + esp * 3, x2 - esp * 3, y2 - esp * 3], outline=OURO, width=esp)
    elif tipo == "bacia":
        d.rounded_rectangle(c, radius=q // 2, fill=(96, 130, 120), outline=BORDA, width=esp)
    else:  # mesa e banco
        d.rectangle(c, fill=(150, 108, 58) if tipo == "mesa" else (168, 128, 70), outline=BORDA, width=esp)


def desenhar(codigo: str, cfg: dict, arenito: Image.Image, areia: Image.Image) -> Image.Image:
    random.seed(codigo)
    q = cfg["px"]
    lado = cfg["quadrados"] * q
    pedra = ladrilhar(arenito, lado, q * 8)
    if "fosso" in cfg:
        tela = ladrilhar(areia, lado, q * 12, 1.05)
        fosso = caixa(cfg, cfg["fosso"])
        colar(tela, ladrilhar(areia, lado, q * 12, 0.6), fosso)
        d = ImageDraw.Draw(tela, "RGBA")
        # tábuas que seguram o fosso
        d.rectangle(fosso, outline=(66, 44, 26), width=q)
        for x in range(fosso[0], fosso[2], q * 2):
            for y in (fosso[1], fosso[3] - q):
                d.rectangle([x, y, x + q // 3, y + q], fill=(110, 76, 44), outline=(40, 26, 14))
        for y in range(fosso[1], fosso[3], q * 2):
            for x in (fosso[0], fosso[2] - q):
                d.rectangle([x, y, x + q, y + q // 3], fill=(110, 76, 44), outline=(40, 26, 14))
        colar(tela, pedra, caixa(cfg, cfg["piso"]))
    else:
        tela = pedra
    for area in cfg.get("areia", []):
        colar(tela, ladrilhar(areia, lado, q * 6, 1.08), caixa(cfg, area))

    d = ImageDraw.Draw(tela, "RGBA")
    for c in cfg.get("caixas", []):
        x1, y1, x2, y2 = caixa(cfg, c)
        for x in range(x1, x2 - q * 3 // 2, q * 2):
            for y in range(y1, y2 - q * 3 // 2, q * 2):
                objeto(d, "mesa", [x, y, x + q * 3 // 2, y + q * 3 // 2], q)
                d.line([x, y, x + q * 3 // 2, y + q * 3 // 2], fill=BORDA, width=3)
    for c in cfg.get("barris", []):
        x1, y1, x2, y2 = caixa(cfg, c)
        for x in range(x1, x2 - q * 3 // 2, q * 2):
            for y in range(y1, y2 - q * 3 // 2, q * 2):
                d.ellipse([x, y, x + q * 8 // 5, y + q * 8 // 5], fill=(140, 96, 52), outline=BORDA, width=5)
                d.ellipse([x + q // 3, y + q // 3, x + q * 5 // 4, y + q * 5 // 4], outline=(90, 62, 34), width=4)
    for tipo, *c in cfg.get("objetos", []):
        objeto(d, tipo, caixa(cfg, c), q)
    f = escala(cfg)
    for linha in cfg.get("sarcofagos", []):
        for x in linha["x"]:
            objeto(d, "sarcofago", caixa(cfg, [x, linha["y"], x + 15, linha["y"] + 34]), q)

    # sombra das paredes sobre o piso, depois as paredes
    sombra = Image.new("L", tela.size, 0)
    ds = ImageDraw.Draw(sombra)
    grossura = max(int(8 * f), q)
    trechos = [t for p in cfg["paredes"] for t in cortar_vaos(p, cfg["portas"])]
    for t in trechos:
        ds.line(caixa(cfg, t), fill=150, width=grossura * 2)
    tela = Image.composite(Image.new("RGB", tela.size, (24, 14, 8)), tela,
                           sombra.filter(ImageFilter.GaussianBlur(q // 2)))
    d = ImageDraw.Draw(tela)
    for t in trechos:
        x1, y1, x2, y2 = caixa(cfg, t)
        m = grossura // 2
        d.rectangle([x1 - m, y1 - m, x2 + m, y2 + m], fill=PEDRA, outline=BORDA, width=4)
        horizontal = y1 == y2
        for k in range((x1 if horizontal else y1), (x2 if horizontal else y2), q * 2):
            j = k + random.randint(-q // 4, q // 4)
            d.line([j, y1 - m, j, y1 + m] if horizontal else [x1 - m, j, x1 + m, j], fill=BORDA, width=3)
    for porta in cfg["portas"]:
        x1, y1, x2, y2 = caixa(cfg, porta)
        m = grossura // 4
        d.rectangle([x1 - m, y1 - m, x2 + m, y2 + m], fill=(112, 82, 46), outline=OURO, width=4)
    return tela


def paredes_yaml(codigo: str, cfg: dict) -> int:
    q = cfg["px"]
    sq = lambda x, y: [round(v / q, 2) for v in ponto(cfg, x, y)]
    linhas = ["# Gerado por scripts/piramide.py; coordenadas em quadrados.", f"code: {codigo}", "niveis:",
              "  terreo:", "    paredes:"]
    n = 0
    secretas = cfg.get("secretas", [])
    for tipo, lista in (("parede", [t for p in cfg["paredes"] for t in cortar_vaos(p, cfg["portas"] + secretas)]),
                        ("porta", cfg["portas"]), ("porta_secreta", secretas)):
        for x1, y1, x2, y2 in lista:
            linhas.append(f"      - {{tipo: {tipo}, caminho: [{sq(x1, y1)}, {sq(x2, y2)}]}}")
            n += 1
    (RAIZ / "dados" / "paredes" / f"{codigo}.yaml").write_text("\n".join(linhas) + "\n", encoding="utf-8",
                                                               newline="\n")
    return n


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    dados = yaml.safe_load((RAIZ / "dados" / "piramide.yaml").read_text(encoding="utf-8"))
    arenito = Image.open(PASTA / "z-17-textura-arenito.webp").convert("RGB")
    areia = Image.open(PASTA / "z-18-textura-areia.webp").convert("RGB")
    for codigo, cfg in dados.items():
        tela = desenhar(codigo, cfg, arenito, areia)
        tela.save(PASTA / ARQUIVOS[codigo], "WEBP", quality=88)
        previa = tela.copy()
        previa.thumbnail((1500, 1500))
        (RAIZ / "previa").mkdir(exist_ok=True)
        previa.save(RAIZ / "previa" / f"piramide-{codigo}.jpg", quality=88)
        print(f"{codigo}: {tela.width}x{tela.height}, {paredes_yaml(codigo, cfg)} segmentos de parede")


if __name__ == "__main__":
    main()
