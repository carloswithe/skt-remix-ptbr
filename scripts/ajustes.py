"""Correções de paredes e luzes feitas no Foundry (documento 03, seção 9.4).

'reimportar' lê entrada/modelo/ajustes/<codigo>.json (Export Data da cena) e guarda só paredes e luzes em
dados/ajustes/<codigo>.json. A cada montagem, 'aplicar_tudo' troca as paredes e as luzes geradas pelas suas,
com IDs do projeto, para uma recompilação nunca apagar o ajuste.
"""
import json
from pathlib import Path

from ids import doc_id

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "entrada" / "modelo" / "ajustes"
GUARDADOS = RAIZ / "dados" / "ajustes"
CAMPOS = {"walls": ("c", "levels", "move", "sight", "light", "sound", "door", "ds", "dir", "threshold"),
          "lights": ("x", "y", "levels", "walls", "vision", "config", "elevation", "rotation", "hidden")}


def reimportar(codigo: str) -> None:
    origem = ENTRADA / f"{codigo}.json"
    if not origem.is_file():
        raise SystemExit(f"não achei {origem.relative_to(RAIZ)}: exporte a cena no Foundry e salve com esse nome")
    cena = json.loads(origem.read_text(encoding="utf-8"))
    achado = cena.get("flags", {}).get("skt-remix-ptbr", {}).get("code")
    if achado and achado != codigo:
        raise SystemExit(f"o arquivo é da cena {achado}, não {codigo}")
    guardado = {colecao: [{k: item[k] for k in campos if k in item} for item in cena.get(colecao, [])]
                for colecao, campos in CAMPOS.items()}
    guardado["largura"], guardado["altura"] = cena["width"], cena["height"]
    GUARDADOS.mkdir(parents=True, exist_ok=True)
    (GUARDADOS / f"{codigo}.json").write_text(json.dumps(guardado, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8")
    print(f"{codigo}: {len(guardado['walls'])} paredes e {len(guardado['lights'])} luzes guardadas. "
          "Rode montar.py, validar.py e compilar.mjs.")


def _aplicar(cena: dict, guardado: dict, no_pacote: bool) -> None:
    codigo = cena["flags"]["skt-remix-ptbr"]["code"]
    if (cena["width"], cena["height"]) != (guardado["largura"], guardado["altura"]):
        raise ValueError(f"{codigo}: a imagem mudou de tamanho desde o ajuste; exporte a cena de novo")
    niveis = {n["_id"] for n in cena["levels"]}
    for colecao, tipo in (("walls", "wall"), ("lights", "light")):
        itens = []
        for n, item in enumerate(guardado[colecao], 1):
            novo = {"_id": doc_id(tipo, f"{codigo}|ajuste|{n:04d}"), **item}
            novo["levels"] = [x for x in item.get("levels", []) if x in niveis] or [cena["levels"][0]["_id"]]
            if no_pacote:
                novo = {"_key": f"!scenes.{colecao}!{cena['_id']}.{novo['_id']}", **novo}
            itens.append(novo)
        cena[colecao] = itens


def aplicar_tudo() -> None:
    if not GUARDADOS.is_dir():
        return
    guardados = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in GUARDADOS.glob("*.json")}
    if not guardados:
        return
    usados = set()
    for arquivo in (RAIZ / "fonte").glob("skt-*/*.json"):
        doc = json.loads(arquivo.read_text(encoding="utf-8"))
        soltas = "walls" in doc
        mudou = False
        for cena in [doc] if soltas else doc.get("scenes", []):
            codigo = cena.get("flags", {}).get("skt-remix-ptbr", {}).get("code")
            if codigo in guardados:
                _aplicar(cena, guardados[codigo], soltas)
                usados.add(codigo)
                mudou = True
        if mudou:
            arquivo.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ajustes aplicados: {sorted(usados)}; sem cena: {sorted(set(guardados) - usados)}")
