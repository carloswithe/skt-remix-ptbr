"""Copia monstros do SRD (fonte do dnd5e em entrada/dnd5e-fonte).

Remove todos os _key, troca o _id do ator pelo ID do projeto, aplica nome e imagens
e tira travessões do texto. Os IDs internos (itens, atividades) são mantidos.
"""
from pathlib import Path

import yaml

from documentos import MOD, stats
from ids import doc_id

MONSTROS = Path(__file__).resolve().parent.parent / "entrada" / "dnd5e-fonte" / "packs" / "_source" / "monsters"


def _limpar(no):
    if isinstance(no, dict):
        return {k: _limpar(v) for k, v in no.items() if k != "_key"}
    if isinstance(no, list):
        return [_limpar(v) for v in no]
    if isinstance(no, str):
        return no.replace(" — ", ", ").replace("—", ", ").replace("–", "-")
    return no


def monstro(arquivo: str, slug: str, token: str, nome: str | None = None, pasta_id: str | None = None,
            unico: bool = False) -> dict:
    """arquivo: nome sem extensão, por exemplo 'goblin'. token: caminho da imagem no módulo."""
    achados = list(MONSTROS.rglob(f"{arquivo}.yml"))
    if len(achados) != 1:
        raise ValueError(f"esperava um '{arquivo}.yml' no SRD, achei {len(achados)}")
    ator = _limpar(yaml.safe_load(achados[0].read_text(encoding="utf-8")))
    ator["_id"] = doc_id("actor", slug)
    ator["name"] = nome or ator["name"]
    ator["img"] = token
    ator["folder"] = pasta_id
    ator["prototypeToken"]["name"] = ator["name"]
    ator["prototypeToken"].setdefault("texture", {})["src"] = token
    ator["prototypeToken"]["actorLink"] = unico
    ator.setdefault("flags", {}).setdefault(MOD, {})["origem"] = "srd"
    ator["_stats"] = stats()
    return ator
