"""Empilha os andares desenhados lado a lado num mapa composto (documento 03, seção 10).

Para cada andar acima ou abaixo da base: gera a imagem do nível (o mapa original escurecido, com o desenho do
andar colado sobre a base) e muda paredes, luzes, notas e tokens daquele desenho para o nível, já deslocados.
Também cria as regiões de escada. Entrada: dados/andares.yaml. Chamado pelos montadores de cena.
"""
from pathlib import Path

import yaml
from PIL import Image, ImageEnhance

RAIZ = Path(__file__).resolve().parent.parent
MODULO = RAIZ / "modulo" / "skt-remix-ptbr"
VISTA = 1600
PREFIXO = "modules/skt-remix-ptbr/"
Image.MAX_IMAGE_PIXELS = 120_000_000


def configuracao() -> dict:
    return yaml.safe_load((RAIZ / "dados" / "andares.yaml").read_text(encoding="utf-8"))


def aplicar(cena, codigo: str) -> None:
    """'cena' é um documentos.Cena já com o nível 'terreo' e todos os elementos."""
    cfg = configuracao().get(codigo)
    if not cfg:
        return
    doc, q = cena.doc, cena.q
    k = max(doc["width"], doc["height"]) / VISTA
    base = cena._niveis["terreo"]
    base["name"] = cfg["base"]["nome"]
    base["elevation"] = {"bottom": cfg["base"]["elevacao"][0], "top": cfg["base"]["elevacao"][1]}
    for token in doc["tokens"]:
        token["elevation"] = base["elevation"]["bottom"]

    original = Image.open(MODULO / base["background"]["src"][len(PREFIXO):]).convert("RGB")
    fundo = ImageEnhance.Brightness(ImageEnhance.Color(original).enhance(0.25)).enhance(0.35)
    pasta = MODULO / "assets" / "maps" / "niveis"
    pasta.mkdir(parents=True, exist_ok=True)

    mudancas = []     # (retângulo em px do mapa, dx, dy, slug)
    for nivel in cfg["niveis"]:
        imagem = fundo.copy()
        for piso in nivel["pisos"]:
            x1, y1, x2, y2 = (round(v * k) for v in piso["de"])
            # o deslocamento vira múltiplo do quadrado para a grade desenhada seguir a do Foundry
            dx, dy = (round(v * k / q) * q for v in piso["mover"])
            imagem.paste(original.crop((x1, y1, x2, y2)), (x1 + dx, y1 + dy))
            mudancas.append(((x1, y1, x2, y2), dx, dy, nivel["slug"]))
        arquivo = f"assets/maps/niveis/{codigo.lower()}-{nivel['slug']}.webp"
        imagem.save(MODULO / arquivo, "WEBP", quality=82)
        cena.nivel(nivel["slug"], nivel["nome"], PREFIXO + arquivo, *nivel["elevacao"])

    def destino(x, y):
        for (x1, y1, x2, y2), dx, dy, slug in mudancas:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return dx, dy, slug
        return None

    for parede in doc["walls"]:
        ax, ay, bx, by = parede["c"]
        achado = destino((ax + bx) / 2, (ay + by) / 2)
        if achado:
            dx, dy, slug = achado
            parede["c"] = [ax + dx, ay + dy, bx + dx, by + dy]
            parede["levels"] = cena._niveis_ids([slug])
    for colecao in ("lights", "notes"):
        for item in doc[colecao]:
            achado = destino(item["x"], item["y"])
            if achado:
                dx, dy, slug = achado
                item["x"], item["y"], item["levels"] = item["x"] + dx, item["y"] + dy, cena._niveis_ids([slug])
    for token in doc["tokens"]:
        meio = token["width"] * q / 2
        achado = destino(token["x"] + meio, token["y"] + meio)
        if achado:
            dx, dy, slug = achado
            token["x"] += dx
            token["y"] += dy
            token["level"] = cena._niveis[slug]["_id"]
            token["elevation"] = cena._niveis[slug]["elevation"]["bottom"]
    for escada in cfg.get("escadas", []):
        x, y, w, h = (v * k / q for v in escada["em"])
        cena.escada((x, y, max(w, 1), max(h, 1)), escada["liga"])
