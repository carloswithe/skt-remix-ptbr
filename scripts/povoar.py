"""Coloca tokens escondidos em volta dos pinos de área (dados/povoar.yaml). Chamado pelos montadores de cena.

Um token só é aceito se couber no mapa, não ficar sobre outro e se a linha do pino até ele não cruzar parede
do mesmo andar. Se faltar lugar, o restante fica de fora e o aviso aparece na montagem.
"""
import math
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def configuracao() -> dict:
    return yaml.safe_load((RAIZ / "dados" / "povoar.yaml").read_text(encoding="utf-8"))


def cruza(a, b, c, d) -> bool:
    def lado(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return lado(a, b, c) * lado(a, b, d) < 0 and lado(c, d, a) * lado(c, d, b) < 0


def aplicar(cena, codigo: str, atores: dict) -> None:
    cfg = configuracao().get(codigo)
    if not cfg:
        return
    doc, q = cena.doc, cena.q
    distancia = doc["grid"]["distance"]
    slugs_por_nivel = {n["_id"]: slug for slug, n in cena._niveis.items()}
    ocupados = [(t["level"], t["x"] + t["width"] * q / 2, t["y"] + t["height"] * q / 2, t["width"] * q / 2)
                for t in doc["tokens"]]
    for chave, grupo in cfg.items():
        chave = str(chave)
        pino = next((n for n in doc["notes"] if n["text"] in (chave, f"Área {chave}")), None)
        if pino is None:
            raise ValueError(f"{codigo}: não há pino '{chave}'")
        nivel = pino["levels"][0]
        origem = (pino["x"], pino["y"])
        paredes = [((w["c"][0], w["c"][1]), (w["c"][2], w["c"][3])) for w in doc["walls"]
                   if nivel in w["levels"] and not w.get("door")]
        for slug, quantos in grupo:
            ator = atores[slug]
            proto = ator["prototypeToken"]
            lado = max(0.5, round(proto.get("width", 1) * 5 / distancia * 2) / 2)
            raio = lado * q / 2
            passo = max(raio * 2, q / 2)
            colocados = 0
            # anéis cada vez maiores em volta do pino
            for anel in range(0, 14):
                for i in range(max(1, 8 * anel)):
                    if colocados == quantos:
                        break
                    angulo = 2 * math.pi * i / max(1, 8 * anel)
                    cx = origem[0] + anel * passo * math.cos(angulo)
                    cy = origem[1] + anel * passo * math.sin(angulo)
                    if not (raio <= cx <= doc["width"] - raio and raio <= cy <= doc["height"] - raio):
                        continue
                    if any(n == nivel and math.hypot(cx - x, cy - y) < raio + r - 1 for n, x, y, r in ocupados):
                        continue
                    if any(cruza(origem, (cx, cy), a, b) for a, b in paredes):
                        continue
                    ocupados.append((nivel, cx, cy, raio))
                    cena.token(proto.get("name") or ator["name"], proto["texture"]["src"],
                               ((cx - raio) / q, (cy - raio) / q), slugs_por_nivel[nivel], ator["_id"],
                               proto.get("disposition", -1), True, lado)
                    doc["tokens"][-1]["actorLink"] = proto.get("actorLink", False)
                    colocados += 1
                if colocados == quantos:
                    break
            if colocados < quantos:
                print(f"{codigo} área {chave}: couberam {colocados} de {quantos} {slug}")
