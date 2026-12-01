"""Converte dados/paredes_montes.yaml em dados/paredes/S3-xx.yaml (em quadrados da cena).

Uso:
    python scripts/paredes_montes.py
"""
import math
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def circulo(x, y, r, lados=8):
    return [(x + r * math.cos(2 * math.pi * i / lados), y + r * math.sin(2 * math.pi * i / lados))
            for i in range(lados + 1)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    dados = yaml.safe_load((RAIZ / "dados" / "paredes_montes.yaml").read_text(encoding="utf-8"))
    mapas = yaml.safe_load((RAIZ / "dados" / "mapas.yaml").read_text(encoding="utf-8"))
    vista = dados.pop("vista")
    for codigo, cfg in dados.items():
        info = mapas[codigo]["cena"]
        por_px = max(info["largura"], info["altura"]) / vista / info["quadrado"]
        maximo = info["quadrados"]
        formas = [("parede", c) for c in cfg.get("parede", [])] + [("terreno", c) for c in cfg.get("terreno", [])]
        formas += [("parede", circulo(*b)) for b in cfg.get("blocos", [])]
        formas += [("terreno", circulo(*a)) for a in cfg.get("arvores", [])]
        linhas = ["# Gerado por scripts/paredes_montes.py; coordenadas em quadrados.", f"code: {codigo}", "niveis:",
                  "  terreo:", "    paredes:" if formas else "    paredes: []"]
        for tipo, pontos in formas:
            caminho = ", ".join(
                f"[{round(min(max(x * por_px, 0), maximo[0]), 2):g}, {round(min(max(y * por_px, 0), maximo[1]), 2):g}]"
                for x, y in pontos)
            linhas.append(f"      - {{tipo: {tipo}, caminho: [{caminho}]}}")
        (RAIZ / "dados" / "paredes" / f"{codigo}.yaml").write_text("\n".join(linhas) + "\n", encoding="utf-8",
                                                                   newline="\n")
        print(codigo, len(formas), "formas")


if __name__ == "__main__":
    main()
