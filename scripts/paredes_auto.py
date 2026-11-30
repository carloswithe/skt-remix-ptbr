"""Traça paredes a partir da cor do mapa e grava dados/paredes/<codigo>.yaml.

A configuração está em dados/paredes_auto.yaml. As coordenadas usam a "vista" do mapa
original (lado maior 1600 px), a mesma dos pinos de dados/atos456.yaml.

Uso:
    python scripts/paredes_auto.py S4-03 [S6-02 ...]
    python scripts/paredes_auto.py            # todos os configurados

Saídas: dados/paredes/<codigo>.yaml e previa/paredes/<codigo>-auto.jpg
"""
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image

from importar_zips import ler_tabela_mapas

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "modulo" / "skt-remix-ptbr" / "assets"
PX = 20  # pixels de trabalho por quadrado
CORES = {"parede": (255, 30, 30), "porta": (30, 90, 255), "porta_trancada": (0, 30, 140),
         "porta_secreta": (170, 0, 200), "janela": (0, 220, 220), "terreno": (255, 140, 0),
         "cortina": (0, 160, 0), "invisivel": (255, 255, 255)}
Image.MAX_IMAGE_PIXELS = 120_000_000


class Mapa:
    def __init__(self, codigo: str, mapas: dict, originais: dict):
        cena = mapas[codigo]["cena"]
        medida = mapas[codigo]["medida"]
        q = medida["quadrado_foundry_origem"]
        dx, dy = next(iter(medida["deslocamentos"].values()))
        self.codigo = codigo
        self.largura, self.altura = cena["quadrados"]
        self.fator = originais[codigo] / 1600
        self.q, self.sobra = q, (dx % q, dy % q)
        im = Image.open(ASSETS / cena["niveis"][0]["arquivo"]).convert("RGB")
        self.im = np.array(im.resize((self.largura * PX, self.altura * PX), Image.Resampling.LANCZOS))

    def sq(self, p):
        """Vista -> quadrados da cena."""
        return tuple((v * self.fator - s) / self.q for v, s in zip(p, self.sobra))

    def px(self, p):
        return tuple(int(round(v * PX)) for v in self.sq(p))

    def poligono(self, forma) -> np.ndarray:
        """[x1,y1,x2,y2] retângulo; {circulo: [x,y,r]}; {oct: ...} não existe; lista de pontos."""
        if isinstance(forma, dict):
            x, y, r = forma["circulo"]
            cx, cy = self.px((x, y))
            raio = r * self.fator / self.q * PX
            return np.array([(cx + raio * np.cos(a), cy + raio * np.sin(a))
                             for a in np.linspace(0, 2 * np.pi, 48, endpoint=False)], np.int32)
        if len(forma) == 4 and not isinstance(forma[0], list):
            x1, y1, x2, y2 = forma
            forma = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
        return np.array([self.px(p) for p in forma], np.int32)


def preencher(mascara, mapa: Mapa, formas, valor: int) -> None:
    for forma in formas or []:
        cv2.fillPoly(mascara, [mapa.poligono(forma)], valor)


def cores_de(lab, mapa: Mapa, pontos, k: int) -> np.ndarray:
    amostras = []
    for p in pontos:
        x, y = mapa.px(p)
        r = PX // 3
        parte = lab[max(y - r, 0):y + r, max(x - r, 0):x + r].reshape(-1, 3)
        amostras.append(parte)
    dados = np.float32(np.vstack(amostras))
    k = min(k, len(dados))
    cv2.setRNGSeed(1)
    _, _, centros = cv2.kmeans(dados, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3,
                               cv2.KMEANS_PP_CENTERS)
    return centros


def mascara_de_chao(mapa: Mapa, cfg: dict, sementes: list) -> np.ndarray:
    suave = cv2.medianBlur(mapa.im, cfg.get("borrao", 7))
    lab = np.float32(cv2.cvtColor(suave, cv2.COLOR_RGB2LAB))
    h, w = lab.shape[:2]
    modo = cfg.get("modo", "cor")
    if modo == "cor":
        chao = cores_de(lab, mapa, cfg.get("chao") or sementes, cfg.get("k", 8))
        rocha = cores_de(lab, mapa, cfg["fundo"], cfg.get("k", 8))
        dist = lambda centros: np.min(np.stack([np.linalg.norm(lab - c, axis=2) for c in centros]), axis=0)
        mascara = (dist(chao) * cfg.get("peso", 1.0) < dist(rocha)).astype(np.uint8) * 255
    elif modo == "escuro":
        # paredes são as manchas escuras; o chão é o resto dentro de 'dentro'
        mascara = (lab[:, :, 0] > cfg.get("limite", 70)).astype(np.uint8) * 255
    elif modo == "neutro":
        # a rocha é escura e sem cor; o chão é todo o resto
        croma = np.hypot(lab[:, :, 1] - 128, lab[:, :, 2] - 128)
        rocha = (lab[:, :, 0] < cfg.get("limite", 90)) & (croma < cfg.get("croma", 7))
        mascara = (~rocha).astype(np.uint8) * 255
    elif modo == "formas":
        mascara = np.zeros((h, w), np.uint8)
    else:
        raise ValueError(f"{mapa.codigo}: modo desconhecido {modo}")
    if cfg.get("dentro"):
        area = np.zeros((h, w), np.uint8)
        preencher(area, mapa, cfg["dentro"], 255)
        mascara &= area
    preencher(mascara, mapa, cfg.get("somar"), 255)
    preencher(mascara, mapa, cfg.get("fora"), 0)
    for x1, y1, x2, y2, *_ in ([] if modo == "formas" else cfg.get("portas", [])):
        cv2.line(mascara, mapa.px((x1, y1)), mapa.px((x2, y2)), 255, int(PX * 0.9))
    if modo == "formas":
        # as salas já vêm desenhadas: nada de suavizar, filtrar ou tapar buracos
        preencher(mascara, mapa, cfg.get("cortar"), 0)
        return mascara
    fecha = cfg.get("fechar", 5)
    abre = cfg.get("abrir", 3)
    if fecha:
        mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (fecha, fecha)))
    if abre:
        mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (abre, abre)))
    preencher(mascara, mapa, cfg.get("cortar"), 0)
    # só ficam as regiões que contêm um pino ou semente, ou que são grandes
    n, rotulos, estat, _ = cv2.connectedComponentsWithStats(mascara, connectivity=4)
    manter = set()
    for p in sementes + cfg.get("sementes", []):
        x, y = mapa.px(p)
        r = PX
        janela = rotulos[max(y - r, 0):y + r, max(x - r, 0):x + r]
        valores, contagem = np.unique(janela[janela > 0], return_counts=True)
        if len(valores):
            manter.add(int(valores[np.argmax(contagem)]))
    minimo = cfg.get("area_solta", 12) * PX * PX
    manter |= {i for i in range(1, n) if estat[i, cv2.CC_STAT_AREA] >= minimo}
    mascara = np.isin(rotulos, list(manter)).astype(np.uint8) * 255
    # tapa buracos pequenos (móveis, grade impressa, tesouro)
    inverso = cv2.bitwise_not(mascara)
    n, rotulos, estat, _ = cv2.connectedComponentsWithStats(inverso, connectivity=8)
    for i in range(1, n):
        if estat[i, cv2.CC_STAT_AREA] < cfg.get("buraco", 4) * PX * PX:
            mascara[rotulos == i] = 255
    return mascara


def caminhos_da_mascara(mapa: Mapa, mascara, cfg: dict) -> list[list]:
    contornos, _ = cv2.findContours(mascara, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    saida = []
    for c in contornos:
        if cv2.arcLength(c, True) < PX * cfg.get("minimo", 4):
            continue
        folga = cfg.get("folga", 0.12 if cfg.get("modo") == "formas" else 0.22)
        simples = cv2.approxPolyDP(c, PX * folga, True)[:, 0, :]
        pontos = [[round(float(x) / PX, 2), round(float(y) / PX, 2)] for x, y in simples]
        pontos.append(pontos[0])
        # não desenha parede sobre a moldura do mapa
        trecho = [pontos[0]]
        for a, b in zip(pontos, pontos[1:]):
            na_borda = any((a[i] <= 0.15 and b[i] <= 0.15) or (a[i] >= m - 0.2 and b[i] >= m - 0.2)
                           for i, m in enumerate((mapa.largura, mapa.altura)))
            if na_borda:
                if len(trecho) > 1:
                    saida.append(trecho)
                trecho = [b]
            else:
                trecho.append(b)
        if len(trecho) > 1:
            saida.append(trecho)
    return saida


def formas_manuais(mapa: Mapa, cfg: dict) -> list[dict]:
    """linhas: [tipo, [x,y], [x,y], ...]; caixas: [x1,y1,x2,y2]; circulos: [x,y,r]."""
    arred = lambda p: [round(v, 2) for v in mapa.sq(p)]
    saida = []
    for tipo, *pontos in cfg.get("linhas", []):
        saida.append({"tipo": tipo, "caminho": [arred(p) for p in pontos]})
    for x1, y1, x2, y2, *tipo in cfg.get("caixas", []):
        cantos = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
        saida.append({"tipo": tipo[0] if tipo else "parede", "caminho": [arred(p) for p in cantos]})
    for x, y, r, *tipo in cfg.get("circulos", []):
        lados = max(8, min(24, int(r / 5)))
        cantos = [(x + r * np.cos(a), y + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, lados + 1)]
        saida.append({"tipo": tipo[0] if tipo else "parede", "caminho": [arred(p) for p in cantos]})
    # arcos: [x, y, raio, de, ate] em graus (0 = direita, sentido horário); a porta fecha o vão
    for x, y, r, de, ate in cfg.get("arcos", []):
        graus = np.linspace(de, ate, max(4, int(abs(ate - de) / 18)))
        cantos = [(x + r * np.cos(np.radians(g)), y + r * np.sin(np.radians(g))) for g in graus]
        saida.append({"tipo": "parede", "caminho": [arred(p) for p in cantos]})
    for x1, y1, x2, y2, *tipo in cfg.get("portas", []):
        saida.append({"tipo": tipo[0] if tipo else "porta", "caminho": [arred((x1, y1)), arred((x2, y2))]})
    return saida


def previa(mapa: Mapa, paredes: list[dict]) -> Path:
    f = min(1.0, 1900 / max(mapa.im.shape[:2]))
    tela = cv2.resize(mapa.im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA).copy()
    for p in paredes:
        pontos = np.array([(x * PX * f, y * PX * f) for x, y in p["caminho"]], np.int32)
        cv2.polylines(tela, [pontos], False, CORES[p["tipo"]], 3 if p["tipo"].startswith("porta") else 2)
    saida = RAIZ / "previa" / "paredes" / f"{mapa.codigo}-auto.jpg"
    saida.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(tela).save(saida, quality=88)
    return saida


def tracar(codigo: str, cfg: dict, mapa: Mapa, pinos: dict) -> list[dict]:
    paredes = []
    if cfg.get("modo", "cor") != "manual":
        sementes = [p for p in pinos.values()]
        mascara = mascara_de_chao(mapa, cfg, sementes)
        paredes = [{"tipo": "parede", "caminho": c} for c in caminhos_da_mascara(mapa, mascara, cfg)]
    paredes = apagar(mapa, paredes, cfg.get("apagar"))
    return paredes + formas_manuais(mapa, cfg)


def apagar(mapa: Mapa, paredes: list[dict], formas) -> list[dict]:
    """Remove os segmentos cujo meio cai numa área sem parede (ar livre, legenda)."""
    if not formas:
        return paredes
    poligonos = [np.array([(x * 1.0, y * 1.0) for x, y in mapa.poligono(f)], np.float32) for f in formas]
    fora = lambda a, b: all(cv2.pointPolygonTest(p, ((a[0] + b[0]) * PX / 2, (a[1] + b[1]) * PX / 2), False) < 0
                            for p in poligonos)
    saida = []
    for parede in paredes:
        trecho = [parede["caminho"][0]]
        for a, b in zip(parede["caminho"], parede["caminho"][1:]):
            if fora(a, b):
                trecho.append(b)
                continue
            if len(trecho) > 1:
                saida.append({"tipo": parede["tipo"], "caminho": trecho})
            trecho = [b]
        if len(trecho) > 1:
            saida.append({"tipo": parede["tipo"], "caminho": trecho})
    return saida


class Compacto(yaml.SafeDumper):
    pass


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    config = yaml.safe_load((RAIZ / "dados" / "paredes_auto.yaml").read_text(encoding="utf-8"))
    mapas = yaml.safe_load((RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))
    cenas = yaml.safe_load((RAIZ / "dados" / "atos456.yaml").read_text(encoding="utf-8"))["cenas"]
    originais = {m["codigo"]: max(m["pixels_previstos"]) for m in ler_tabela_mapas()}
    for codigo in sys.argv[1:] or list(config):
        cfg = config[codigo]
        mapa = Mapa(codigo, mapas, originais)
        paredes = tracar(codigo, cfg, mapa, cenas.get(codigo, {}).get("pinos", {}))
        limite = lambda p: [min(max(p[0], 0), mapa.largura), min(max(p[1], 0), mapa.altura)]
        linhas = ["# Gerado por scripts/paredes_auto.py; coordenadas em quadrados da grade.", f"code: {codigo}",
                  "niveis:", "  terreo:", "    paredes:"]
        for p in paredes:
            caminho = ", ".join(f"[{float(x):g}, {float(y):g}]" for x, y in map(limite, p["caminho"]))
            linhas.append(f"      - {{tipo: {p['tipo']}, caminho: [{caminho}]}}")
        if not paredes:
            linhas[-1] = "    paredes: []"
        destino = RAIZ / "dados" / "paredes" / f"{codigo}.yaml"
        destino.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
        segmentos = sum(len(p["caminho"]) - 1 for p in paredes)
        portas = sum(p["tipo"].startswith("porta") for p in paredes)
        print(f"{codigo}: {segmentos} segmentos, {portas} portas -> {previa(mapa, paredes).relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
