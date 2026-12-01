"""Cenas dos 100 mapas do Capítulo 3, no compêndio de cenas skt-mapas-fronteira.

Entradas: tabela 14.2 do documento 01, imagens em assets/maps/c3 e, quando houver,
dados/paredes/C3-xxx.yaml (coordenadas em quadrados de 5 pés). Chamado por montar.py.
"""
import json
import re

import numpy as np
import yaml
from PIL import Image

from documentos import ASSETS, MOD, Cena, pasta, stats
from ids import doc_id

PACOTE = "skt-mapas-fronteira"
# perfil de luz do documento 01, valores da seção 9.3 do documento 03: (escuridão, luz global)
LUZ = {"D": (0, True), "C": (0, True), "N": (0.6, False), "E": (1, False), "I": (0.5, False)}
COM_FOCOS = {"N", "E", "I"}


def tabela(doc01: str) -> list[dict]:
    bloco = doc01[doc01.index("### 14.2"):doc01.index("### 14.3")]
    regiao, saida = None, []
    for linha in bloco.splitlines():
        if linha.startswith("#### "):
            regiao = linha[5:].strip()
        elif linha.startswith("| C3-"):
            codigo, nome, categoria, locais, grade, luz, paredes = [c.strip() for c in linha.strip("|").split("|")]
            largura, altura = (int(v) for v in grade.split("x"))
            saida.append({"codigo": codigo, "nome": nome, "categoria": categoria, "locais": locais,
                          "grade": (largura, altura), "luz": luz, "paredes": paredes, "regiao": regiao})
    if len(saida) != 100:
        raise ValueError(f"esperava 100 mapas na seção 14.2, achei {len(saida)}")
    return saida


def id_da_cena(codigo: str) -> str:
    return doc_id("scene", codigo)


def ligar_atlas(texto: str) -> str:
    """Troca cada código C3-xxx pelo link da cena no compêndio."""
    return re.sub(r"C3-\d{3}",
                  lambda c: f"@UUID[Compendium.{MOD}.{PACOTE}.Scene.{id_da_cena(c.group(0))}]{{{c.group(0)}}}", texto)


def focos(imagem: Image.Image, quadrados: tuple[int, int], maximo: int = 14) -> list[tuple[float, float, str]]:
    """Pontos de luz pintados no mapa: manchas pequenas, muito claras e saturadas."""
    por_quadrado = 10
    peq = imagem.resize((quadrados[0] * por_quadrado, quadrados[1] * por_quadrado), Image.Resampling.BOX)
    hsv = np.array(peq.convert("HSV"), dtype=np.int16)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    quente = (h <= 32) & (s > 130) & (v > 225)
    frio = (h >= 105) & (h <= 140) & (s > 110) & (v > 235)
    achados = []
    for mascara, cor in ((quente, "#ff9a3c"), (frio, "#4fe0c0")):
        visto = np.zeros(mascara.shape, bool)
        for y, x in zip(*np.nonzero(mascara)):
            if visto[y, x]:
                continue
            pilha, pontos = [(y, x)], []
            visto[y, x] = True
            while pilha:
                a, b = pilha.pop()
                pontos.append((a, b))
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= c < mascara.shape[0] and 0 <= d < mascara.shape[1] and mascara[c, d] and not visto[c, d]:
                        visto[c, d] = True
                        pilha.append((c, d))
            if 3 <= len(pontos) <= 250:
                ys, xs = zip(*pontos)
                achados.append((len(pontos), float(np.mean(xs)) / por_quadrado, float(np.mean(ys)) / por_quadrado, cor))
    saida = []
    for _, x, y, cor in sorted(achados, reverse=True):
        if all((x - a) ** 2 + (y - b) ** 2 > 9 for a, b, _ in saida):
            saida.append((round(x, 2), round(y, 2), cor))
        if len(saida) == maximo:
            break
    return saida


def cena(mapa: dict, modulo, raiz, pasta_id: str, imagens: dict) -> dict:
    codigo = mapa["codigo"]
    arquivo = imagens[codigo]
    src = f"{ASSETS}/maps/c3/{arquivo.name}"
    largura, altura = mapa["grade"]
    escuridao, global_ = LUZ[mapa["luz"]]
    c = Cena(codigo, f"{codigo} · {mapa['nome']}", largura * 100, altura * 100, 100, 5, escuridao, global_,
             f"{ASSETS}/thumbs/{codigo.lower()}.webp")
    c.doc["folder"] = pasta_id
    c.nivel("terreo", "Térreo", src, 0, 20)
    dados = raiz / "dados" / "paredes" / f"{codigo}.yaml"
    if dados.is_file():
        prender = lambda p: (min(max(p[0], 0), largura), min(max(p[1], 0), altura))
        for parede in yaml.safe_load(dados.read_text(encoding="utf-8"))["niveis"]["terreo"]["paredes"] or []:
            for a, b in zip(parede["caminho"], parede["caminho"][1:]):
                if prender(a) != prender(b):
                    c.parede(parede["tipo"], prender(a), prender(b), "terreo")
    if mapa["luz"] in COM_FOCOS:
        with Image.open(arquivo) as im:
            for x, y, cor in focos(im.convert("RGB"), mapa["grade"]):
                c.luz((x, y), 15, 30, "terreo", cor, "torch" if cor == "#ff9a3c" else None)
    luzes_extra(c, codigo, raiz)
    return c.doc


def com_chaves(doc: dict) -> dict:
    """Pacote de cenas: o documento e cada item interno precisam de _key."""
    ident = doc["_id"]
    doc = {"_key": f"!scenes!{ident}", **doc}
    for colecao in ("levels", "walls", "lights", "tokens", "notes", "regions", "tiles", "drawings", "sounds"):
        doc[colecao] = [{"_key": f"!scenes.{colecao}!{ident}.{item['_id']}", **item} for item in doc[colecao]]
    return doc


def luzes_extra(cena, codigo: str, raiz) -> None:
    """Soma as fontes marcadas à mão em dados/luzes_extra.yaml."""
    dados = yaml.safe_load((raiz / "dados" / "luzes_extra.yaml").read_text(encoding="utf-8"))
    for tipo, pontos in dados["cenas"].get(codigo, {}).items():
        claro, penumbra, cor, animacao = dados["tipos"][tipo]
        for x, y in pontos:
            cena.luz((x, y), claro, penumbra, "terreo", cor, animacao)


def montar(modulo, raiz, doc01: str) -> None:
    imagens = {p.name[:6].upper(): p for p in (modulo / "assets" / "maps" / "c3").glob("*.webp")}
    destino = raiz / "fonte" / PACOTE
    destino.mkdir(parents=True, exist_ok=True)
    mapas = tabela(doc01)
    regioes = list(dict.fromkeys(m["regiao"] for m in mapas))
    pastas = {}
    for ordem, nome in enumerate(regioes, 1):
        doc = pasta("Scene", nome, f"c3|{nome}")
        doc.update(sort=ordem * 100000, sorting="a", _stats=stats())
        pastas[nome] = doc["_id"]
        (destino / f"pasta-{ordem}.json").write_text(
            json.dumps({"_key": f"!folders!{doc['_id']}", **doc}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
    paredes = luzes = com_parede = 0
    for mapa in mapas:
        doc = cena(mapa, modulo, raiz, pastas[mapa["regiao"]], imagens)
        paredes += len(doc["walls"])
        luzes += len(doc["lights"])
        com_parede += bool(doc["walls"])
        (destino / f"{mapa['codigo'].lower()}.json").write_text(
            json.dumps(com_chaves(doc), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{PACOTE}: {len(mapas)} cenas em {len(regioes)} regiões, {com_parede} com paredes, "
          f"{paredes} paredes, {luzes} luzes")
