"""Quando existe o retrato novo de um nomeado, ele vira a imagem de ficha do ator (documento 05).

O token continua no caminho de sempre: quem troca o desenho dele é substituir_nomeados.py. Chamado por montar.py
antes de ler os atores. Para desligar a regra, remova a chamada ou os retratos.
"""
import json
import re
import unicodedata
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "modulo" / "skt-remix-ptbr" / "assets"
PREFIXO = "modules/skt-remix-ptbr/assets/"


def _norm(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", texto).lower())


def disponiveis() -> dict[str, str]:
    """nome normalizado do token oficial -> caminho do retrato novo que já existe."""
    itens = yaml.safe_load((RAIZ / "dados" / "nomeados.yaml").read_text(encoding="utf-8"))["nomeados"]
    saida = {}
    for item in itens:
        arquivo = f"art/npcs/{item['codigo'].lower()}-{item['slug']}-retrato.webp"
        if (ASSETS / arquivo).is_file():
            saida[_norm(item["oficial"])] = PREFIXO + arquivo
    return saida


def aplicar() -> int:
    retratos = disponiveis()
    trocados = 0
    for caminho in sorted((RAIZ / "fonte" / "_comum" / "atores").glob("*.json")):
        ator = json.loads(caminho.read_text(encoding="utf-8"))
        token = ator["prototypeToken"]["texture"]["src"]
        if not token.startswith(PREFIXO + "tokens/"):
            continue
        novo = retratos.get(_norm(Path(token).stem))
        if novo and ator.get("img") != novo:
            ator["img"] = novo
            caminho.write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            trocados += 1
    return trocados
