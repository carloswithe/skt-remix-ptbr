"""Atores e itens do Ato 1, a partir do SRD com os ajustes aprovados em previa/fichas-ato1.md.

Grava fonte/_comum/atores/<slug>.json e fonte/_comum/itens/<slug>.json (sem _key).

Uso:
    python scripts/atores.py
"""
import copy
import json
import sys
from pathlib import Path

import yaml

from documentos import ASSETS, MOD, stats
from ids import doc_id
from srd import MONSTROS, _limpar, monstro

RAIZ = Path(__file__).resolve().parent.parent
FONTE_SRD = MONSTROS.parent
COMUM = RAIZ / "fonte" / "_comum"
CATEGORIAS = ["PdMs", "Gigantes", "Dragões", "Humanoides", "Bestas e monstros", "Mortos-vivos",
              "Elementais e construtos"]


def pasta_id(categoria: str) -> str:
    return doc_id("folder", f"ator|ato1|{categoria}")


def _ler(caminho: Path) -> dict:
    return _limpar(yaml.safe_load(caminho.read_text(encoding="utf-8")))


def item_srd(subpasta: str, arquivo: str, dono: str, nome: str | None = None) -> dict:
    achados = list((FONTE_SRD / subpasta).rglob(f"{arquivo}.yml"))
    if not achados:
        raise ValueError(f"item do SRD não encontrado: {subpasta}/{arquivo}")
    item = _ler(sorted(achados)[0])
    item["_id"] = doc_id("item", f"{dono}|{arquivo}")
    item["name"] = nome or item["name"]
    item["folder"] = None
    item["_stats"] = stats()
    return item


def achar(ator: dict, nome: str) -> dict:
    for item in ator["items"]:
        if item["name"] == nome:
            return item
    raise KeyError(f"{ator['name']}: sem item '{nome}' (tem {[i['name'] for i in ator['items']]})")


def remover(ator: dict, *nomes: str) -> None:
    ator["items"] = [i for i in ator["items"] if i["name"] not in nomes]


def traco(ator: dict, slug: str, nome: str, texto: str) -> None:
    ator["items"].append({
        "_id": doc_id("item", f"{slug}|{nome}"), "name": nome, "type": "feat", "img": "icons/svg/aura.svg",
        "system": {"description": {"value": f"<p>{texto}</p>", "chat": ""}, "activities": {}},
        "effects": [], "folder": None, "sort": 0, "ownership": {"default": 0}, "flags": {}, "_stats": stats()})


def dano(item: dict, numero: int, dado: int, tipo: str | None = None) -> None:
    base = item["system"]["damage"]["base"]
    base["number"], base["denomination"] = numero, dado
    if tipo:
        base["types"] = [tipo]


def bonus_ataque(item: dict, valor: int) -> None:
    for atividade in item["system"]["activities"].values():
        if atividade.get("type") == "attack":
            atividade["attack"]["bonus"] = str(valor)


def pv(ator: dict, maximo: int, atual: int | None = None, formula: str = "") -> None:
    hp = ator["system"]["attributes"]["hp"]
    hp["max"], hp["value"], hp["formula"] = maximo, atual if atual is not None else maximo, formula


def ca(ator: dict, valor: int) -> None:
    ator["system"]["attributes"]["ac"] = {"calc": "flat", "flat": valor, "formula": ""}


def atributos(ator: dict, **valores: int) -> None:
    for chave, valor in valores.items():
        ator["system"]["abilities"][chave]["value"] = valor


def bio(ator: dict, html: str) -> None:
    ator["system"].setdefault("details", {}).setdefault("biography", {})["value"] = html
    ator["system"]["details"]["biography"]["public"] = ""


# slug, base SRD, nome, token, categoria, único
BASICOS = [
    ("goblin", "goblin", "Goblin", "goblin", "Humanoides", False),
    ("worg", "worg", "Worg", "worg", "Bestas e monstros", False),
    ("specter", "specter", "Specter", "specter", "Mortos-vivos", False),
    ("flying-sword", "flying-sword", "Flying Sword", "flying-sword", "Elementais e construtos", False),
    ("flying-snake", "flying-snake", "Flying Snake", "poisonous-snake", "Bestas e monstros", False),
    ("guard", "guard", "Guarda de Nandar", "guard", "Humanoides", False),
    ("commoner", "commoner", "Aldeão", "commoner", "Humanoides", False),
    ("bandit", "bandit", "Seven Snake (bandido)", "bandit", "Humanoides", False),
    ("riding-horse", "riding-horse", "Riding Horse", "riding-horse", "Bestas e monstros", False),
    ("draft-horse", "draft-horse", "Draft Horse", "draft-horse", "Bestas e monstros", False),
    ("orc", "orc", "Orc Ear Seeker", "orc", "Humanoides", False),
    ("ogre", "ogre", "Ogre", "ogre", "Gigantes", False),
    ("black-pudding", "black-pudding", "Black Pudding (o Blob)", "black-pudding", "Bestas e monstros", False),
    ("giant-rat", "giant-rat", "Giant Rat", "rat", "Bestas e monstros", False),
    ("cultist", "cultist", "Cultista do Ódio Uivante", "cultist", "Humanoides", False),
    ("giant-vulture", "giant-vulture", "Giant Vulture", "giant-vulture", "Bestas e monstros", False),
    ("invisible-stalker", "invisible-stalker", "Invisible Stalker", "invisible-stalker",
     "Elementais e construtos", False),
    ("amarath", "cult-fanatic", "Amarath", "cult-fanatic", "PdMs", True),
    ("nvon", "cult-fanatic", "N'von", "cult-fanatic", "PdMs", True),
    ("clarion", "adult-silver-dragon", "Clarion", "silver-dragon", "Dragões", True),
    ("griffon", "griffon", "Griffon", "griffin", "Bestas e monstros", False),
    ("roc", "roc", "Roc de Alitook", "bloodhawk", "Bestas e monstros", True),
    ("elfo-ardeep", "scout", "Elfo de Ardeep", "scout", "Humanoides", False),
    ("rond", "scout", "Rond Flechalar", "scout", "PdMs", True),
    ("morak", "commoner", "Morak Ur'gray", "morak-ur-gray", "PdMs", True),
    ("daphne", "commoner", "Daphne Featherstone", "commoner", "PdMs", True),
    ("kella", "spy", "Kella Darkhor", "kella-darkhor", "PdMs", True),
    ("xolkin", "bandit-captain", "Xolkin Alassandar", "xolkin-alassandar", "PdMs", True),
    ("hark", "goblin", "Hark, chefe goblin", "goblin-boss", "PdMs", True),
    ("gurrash", "gladiator", "Gurrash, chefe de guerra", "orc-war-chief", "PdMs", True),
    ("norgra", "priest", "Norgra Caolho", "orc-eye-of-gruumsh", "PdMs", True),
    ("anao-escudo", "veteran", "Anão do escudo", "veteran", "Humanoides", False),
    ("tressym", "cat", "Rillix (tressym)", "tressym", "PdMs", True),
    ("zephyros", "cloud-giant", "Zephyros", "zephyros", "PdMs", True),
    ("alitook", "fire-giant", "Alitook", None, "PdMs", True),
    ("goblin-fraco", "goblin", "Goblin não combatente", "goblin", "Humanoides", False),
]

BIOS = {
    "morak": "Anão do escudo, dono da estalagem de Nightstone. Otimista e líder por falta de outro. Quer ver a vila de pé outra vez.",
    "daphne": "Dama de companhia de Lady Nandar. Apavorada e arrependida de ter ido para as cavernas.",
    "kella": "Espiã Zhentarim disfarçada de monja viajante. Fria, paciente, quer a vila como base da Black Network.",
    "xolkin": "Líder das Seven Snakes. Charmoso e impiedoso, apaixonado por Kella, que não corresponde.",
    "hark": "Chefe goblin. Covarde esperto: negocia antes de morrer.",
    "gurrash": "Chefe de guerra dos Ear Seekers, já ferido por flechas élficas.",
    "norgra": "Tenente de Gurrash, devota de Gruumsh, assume se o chefe cair.",
    "zephyros": "Gigante das nuvens mago, neutro e bom, excêntrico. Ouviu de entidades que estes pequenos podem restaurar o Ordenamento.",
    "rond": "Líder dos elfos de Ardeep. Não gosta da vila, gosta menos ainda de orcs.",
    "tressym": "Gato alado dos Xelbrin. Esconde-se nos destroços da casa.",
    "amarath": "Cultista do ar que fala em nome de Yan-C-Bin. Carrega a mochila com o caçador invisível.",
    "nvon": "Cultista do ar. Carrega a bolsa de pó de pixie para presentear Zephyros.",
    "clarion": "Dragão de prata que deve um favor à rainha de Mithral Hall e traz os anões.",
    "alitook": "Gigante do deserto que caça crânios para a Emira. Voa em um roc.",
}

MAGIAS_ZEPHYROS = [
    "mending", "message", "prestidigitation", "ray-of-frost", "shocking-grasp", "comprehend-languages",
    "charm-person", "shield", "magic-missile", "levitate", "gust-of-wind", "nondetection", "tongues",
    "protection-from-energy", "conjure-minor-elementals", "resilient-sphere", "greater-invisibility",
    "cone-of-cold", "contact-other-plane", "mass-suggestion",
]


def ajustar(slug: str, a: dict) -> None:
    s = a["system"]
    if slug == "morak":
        s["details"]["alignment"] = "Leal e Bom"
    elif slug == "daphne":
        s["details"]["alignment"] = "Leal e Bom"
    elif slug == "kella":
        s["details"]["alignment"] = "Neutro e Mau"
    elif slug == "xolkin":
        s["details"]["alignment"] = "Leal e Mau"
        a["items"].append(pocao_invulnerabilidade(slug))
    elif slug == "goblin-fraco":
        ca(a, 10)
        pv(a, 1)
        remover(a, "Scimitar", "Shortbow", "Shield", "Leather Armor", "Nimble Escape")
        s["details"]["cr"] = 0
    elif slug == "hark":
        ca(a, 17)
        pv(a, 21, formula="6d6")
        s["details"]["cr"] = 1
        traco(a, slug, "Ataques Múltiplos", "Hark faz dois ataques com a cimitarra.")
    elif slug == "gurrash":
        ca(a, 16)
        pv(a, 93, atual=60)
        s["details"]["cr"] = 4
        s["details"]["alignment"] = "Caótico e Mau"
        remover(a, "Spear", "Shield Bash", "Shield", "Multiattack")
        machado = item_srd("items/weapon", "greataxe", slug, "Machado grande")
        machado["system"]["equipped"] = True
        bonus_ataque(machado, 1)
        a["items"].append(machado)
        traco(a, slug, "Ataques Múltiplos", "Gurrash faz dois ataques com o machado grande.")
        traco(a, slug, "Grito de guerra", "Uma vez por dia, os orcs aliados que o ouvem somam 1d4 nas jogadas de ataque até o próximo turno de Gurrash.")
    elif slug == "norgra":
        atributos(a, str=16)
        s["details"]["alignment"] = "Caótico e Mau"
        remover(a, "Mace")
        lanca = item_srd("items/weapon", "spear", slug, "Lança")
        lanca["system"]["equipped"] = True
        a["items"].append(lanca)
    elif slug == "anao-escudo":
        s["details"]["alignment"] = "Leal e Bom"
        s["attributes"]["movement"]["walk"] = 25
        s["attributes"]["senses"]["darkvision"] = 60
        s["traits"]["dr"] = {"value": ["poison"], "bypasses": [], "custom": ""}
        remover(a, "Longsword", "Shortsword")
        for arquivo, nome in (("battleaxe", "Machado de batalha"), ("handaxe", "Machadinha")):
            arma = item_srd("items/weapon", arquivo, slug, nome)
            arma["system"]["equipped"] = True
            a["items"].append(arma)
        a["items"].append(item_srd("items/potion", "potion-of-gaseous-form", slug))
        traco(a, slug, "Resiliência anã", "Vantagem nos testes de resistência contra veneno.")
    elif slug == "tressym":
        ca(a, 12)
        pv(a, 5, formula="2d4")
        atributos(a, str=3, dex=15, con=10, int=11, wis=12, cha=12)
        s["attributes"]["movement"].update(walk=40, climb=30, fly=40)
        s["attributes"]["senses"]["darkvision"] = 60
        s["traits"]["di"] = {"value": ["poison"], "bypasses": [], "custom": ""}
        s["traits"]["ci"] = {"value": ["poisoned"], "custom": ""}
        s["details"]["alignment"] = "Caótico e Neutro"
        s["details"]["cr"] = 0
        s.setdefault("skills", {}).setdefault("prc", {})["value"] = 2
        s["skills"].setdefault("ste", {})["value"] = 1
        traco(a, slug, "Ver o invisível", "A até 18 m, nada invisível por magia se esconde dele.")
        traco(a, slug, "Faro aguçado e sentir veneno", "Vantagem em Percepção pelo faro. Percebe veneno pelo paladar, tato ou olfato.")
    elif slug == "zephyros":
        s["details"]["alignment"] = "Neutro e Bom"
        s["details"]["cr"] = 13
        atributos(a, int=18)
        s["attributes"]["spellcasting"] = "int"
        s["details"]["spellLevel"] = 12
        for nivel, vagas in enumerate((4, 3, 3, 3, 2, 1), 1):
            s.setdefault("spells", {})[f"spell{nivel}"] = {"value": vagas, "override": vagas}
        cajado = achar(a, "Morningstar")
        cajado["name"] = "Cajado dos Magos (gigante)"
        dano(cajado, 3, 6, "bludgeoning")
        cajado["system"]["magicalBonus"] = 2
        cajado["system"]["properties"] = sorted(set(cajado["system"].get("properties", [])) | {"mgc"})
        for magia in MAGIAS_ZEPHYROS:
            item = item_srd("spells", magia, slug)
            item["system"]["preparation"] = {"mode": "prepared", "prepared": True}
            a["items"].append(item)
        traco(a, slug, "Magias fora do SRD", "Também tem Crown of Madness preparada (2º nível).")
    elif slug == "alitook":
        ca(a, 17)
        pv(a, 175)
        atributos(a, str=23)
        s["details"]["cr"] = 9
        s["details"]["alignment"] = "Neutro e Mau"
        s["attributes"]["movement"]["walk"] = 40
        s["traits"]["di"] = {"value": [], "bypasses": [], "custom": ""}
        s["traits"]["dr"] = {"value": ["fire"], "bypasses": [], "custom": ""}
        espada = achar(a, "Greatsword")
        espada["name"] = "Cimitarra gigante"
        dano(espada, 4, 8, "slashing")
        rocha = achar(a, "Rock")
        rocha["name"] = "Pedra"
        traco(a, slug, "Esconder-se na areia", "Vantagem para se esconder na areia.")
        traco(a, slug, "Rajada de areia (recarga 5-6)", "Criaturas a até 3 m fazem um teste de resistência de Constituição CD 16 ou ficam cegas até o fim do próximo turno.")


def pocao_invulnerabilidade(dono: str) -> dict:
    item = item_srd("items/potion", "potion-of-healing", dono, "Potion of Invulnerability")
    item["_id"] = doc_id("item", f"{dono}|potion-of-invulnerability")
    item["system"]["description"] = {"value": "<p>Poção rara. Por 1 minuto depois de beber, quem a tomou tem resistência a todo dano.</p>", "chat": ""}
    item["system"]["activities"] = {}
    item["system"].pop("identifier", None)
    return item


def po_de_pixie(dono: str) -> dict:
    item = pocao_invulnerabilidade(dono)
    item["_id"] = doc_id("item", f"{dono}|po-de-pixie")
    item["name"] = "Pó de pixie (10 pitadas)"
    item["system"]["description"]["value"] = (
        "<p>Uma pitada substitui o componente material de uma magia de encantamento de 3º nível ou menor. "
        "Polvilhada sobre uma criatura, role d100: 01-70 voo 18 m por 10 minutos; 71-80 Constituição CD 11 ou "
        "inconsciente por 1 minuto; 81-90 Sabedoria CD 11 ou efeito de confusion; 91-00 invisível por 1 hora, "
        "até atacar, causar dano ou conjurar.</p>")
    return item


ITENS = [("potion-of-healing", "items/potion"), ("potion-of-heroism", "items/potion"),
         ("potion-of-gaseous-form", "items/potion")]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    (COMUM / "atores").mkdir(parents=True, exist_ok=True)
    (COMUM / "itens").mkdir(parents=True, exist_ok=True)
    for slug, base, nome, token, categoria, unico in BASICOS:
        imagem = (f"{ASSETS}/tokens/{token}.webp" if token
                  else f"{ASSETS}/tokens/z-01-gigante-deserto-guerreiro-token.webp")
        ator = monstro(base, slug, imagem, nome, pasta_id(categoria), unico)
        ajustar(slug, ator)
        if slug in BIOS:
            bio(ator, f"<p>{BIOS[slug]}</p>")
        if unico and slug in ("morak", "daphne", "kella", "xolkin", "rond", "tressym"):
            ator["prototypeToken"]["disposition"] = 0
        if slug == "zephyros":
            ator["prototypeToken"]["disposition"] = 1
        ator["flags"].setdefault(MOD, {})["code"] = slug
        (COMUM / "atores" / f"{slug}.json").write_text(
            json.dumps(ator, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    itens = [item_srd(pasta, arquivo, "tesouro") for arquivo, pasta in ITENS]
    itens += [pocao_invulnerabilidade("tesouro"), po_de_pixie("tesouro")]
    for item in itens:
        copia = copy.deepcopy(item)
        copia["folder"] = doc_id("folder", "item|ato1|Tesouro")
        slug = copia["name"].lower().split(" (")[0].replace(" ", "-").replace("ó", "o")
        (COMUM / "itens" / f"{slug}.json").write_text(
            json.dumps(copia, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(BASICOS)} atores e {len(itens)} itens")


if __name__ == "__main__":
    main()
