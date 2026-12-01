"""Atores do Ato 3: PdMs do capítulo, monstros das tabelas de encontro, do Eye e do dirigível.

Uso:
    python scripts/atores_ato3.py
"""
import json
import sys

from atores import COMUM, achar, atributos, bio, ca, dano, item_srd, pv, remover, traco
from documentos import ASSETS, MOD
from ids import doc_id
from srd import monstro

def pasta(categoria: str) -> str:
    return doc_id("folder", f"ator|ato3|{categoria}")


# slug: (base SRD, nome, token ou None, categoria, único)
ATORES = {
    "harshnag": ("frost-giant", "Harshnag", "harshnag", "PdMs", True),
    "krowen": ("mage", "Krowen Valharrow", "mage", "PdMs", True),
    "moog": ("hill-giant", "Moog", "hill-giant", "PdMs", True),
    "harthos": ("knight", "Lorde Harthos Zymorven", "knight", "PdMs", True),
    "wormblod": ("berserker", "Wormblod", "berserker", "PdMs", True),
    "noori": ("berserker", "Noori", "berserker", "PdMs", True),
    "xama-uthgardt": ("druid", "Uthgardt Shaman", "uthgardt-shaman", "Humanoides", False),
    "delsephine": ("cult-fanatic", "Delsephine", "a5-6-delsephine-token", "PdMs", True),
    "tripulante": ("cultist", "Tripulante do Culto", "cultist", "Humanoides", False),
    "eigeron": ("ghost", "Fantasma de Eigeron", "eigeron-s-ghost", "PdMs", True),
    "iymrith": ("ancient-blue-dragon", "Iymrith", "iymrith", "PdMs", True),
    "rainha-aranha": ("giant-spider", "Aranha de gelo rainha", "giant-spider", "Bestas e monstros", True),
    "aranha-gelo": ("giant-spider", "Aranha de gelo", "giant-spider", "Bestas e monstros", False),
    "enxame-aranhas": ("swarm-of-insects", "Enxame de aranhas", "spiders", "Bestas e monstros", False),
    "remorhaz": ("remorhaz", "Remorhaz", "rhemoraz", "Bestas e monstros", False),
    "young-remorhaz": ("remorhaz", "Young Remorhaz", "rhemoraz", "Bestas e monstros", False),
    "estatua-eye": ("stone-golem", "Estátua da armadilha", "stone-golem", "Elementais e construtos", True),
    "young-white-dragon": ("young-white-dragon", "Young White Dragon", "white-dragon", "Dragões", False),
    "ancient-white-dragon": ("ancient-white-dragon", "Ancient White Dragon", "white-dragon", "Dragões", False),
    "young-green-dragon": ("young-green-dragon", "Young Green Dragon", "green-dragon", "Dragões", False),
    "young-silver-dragon": ("young-silver-dragon", "Young Silver Dragon", "silver-dragon", "Dragões", False),
    "young-brass-dragon": ("young-brass-dragon", "Young Brass Dragon", "brass-dragon", "Dragões", False),
    "air-elemental": ("air-elemental", "Air Elemental", "air-elemental", "Elementais e construtos", False),
    "fire-elemental": ("fire-elemental", "Fire Elemental", "magmin", "Elementais e construtos", False),
    "stone-giant": ("stone-giant", "Stone Giant", "stone-giant", "Gigantes", False),
    "cloud-giant": ("cloud-giant", "Cloud Giant", "cloud-giant", "Gigantes", False),
    "storm-giant": ("storm-giant", "Storm Giant", "storm-giant", "Gigantes", False),
    "bandit-captain": ("bandit-captain", "Bandit Captain", "bandit-captain", "Humanoides", False),
    "tribal-warrior": ("tribal-warrior", "Tribal Warrior", "tribal-warrior", "Humanoides", False),
    "berserker": ("berserker", "Berserker", "berserker", "Humanoides", False),
    "werewolf": ("werewolf", "Werewolf", "werewolf", "Humanoides", False),
    "wolf": ("wolf", "Wolf", "wolf", "Bestas e monstros", False),
    "elk": ("elk", "Elk", "elk", "Bestas e monstros", False),
    "giant-elk": ("giant-elk", "Giant Elk", "elk", "Bestas e monstros", False),
    "mammoth": ("mammoth", "Mammoth", None, "Bestas e monstros", False),
    "brown-bear": ("brown-bear", "Brown Bear", "brown-bear", "Bestas e monstros", False),
    "polar-bear": ("polar-bear", "Polar Bear", "polar-bear", "Bestas e monstros", False),
    "sabre": ("saber-toothed-tiger", "Saber-Toothed Tiger", None, "Bestas e monstros", False),
    "crag-cat": ("saber-toothed-tiger", "Crag Cat", "crag-cat", "Bestas e monstros", False),
    "yeti": ("brown-bear", "Yeti", "yeti", "Bestas e monstros", False),
    "hippogriff": ("hippogriff", "Hippogriff", "hippogriff", "Bestas e monstros", False),
    "bulette": ("bulette", "Bulette", "bulette", "Bestas e monstros", False),
    "troll": ("troll", "Troll", "troll", "Gigantes", False),
    "ettin": ("ettin", "Ettin", "ettin", "Gigantes", False),
    "wyvern": ("wyvern", "Wyvern", "wyvern", "Dragões", False),
    "manticore": ("manticore", "Manticore", "manticore", "Bestas e monstros", False),
    "harpy": ("harpy", "Harpy", "harpy", "Bestas e monstros", False),
    "ghost": ("ghost", "Ghost", "ghost", "Mortos-vivos", False),
    "skeleton": ("skeleton", "Skeleton", "skeleton", "Mortos-vivos", False),
}

BIOS = {
    "harshnag": "Gigante do gelo caótico e bom, aliado dos povos pequenos. Leva o grupo ao Eye of the All-Father.",
    "krowen": "Mago dos Harpers na Torre da Lua Cintilante, em Everlund. Cuida da rede de teletransporte.",
    "moog": "Gigante da colina trancada na Torre Antiga para chorar em paz.",
    "harthos": "Senhor do Salão Zymorven, caótico e bom. Guarda a espada mata-gigantes.",
    "wormblod": "Grande chefe da tribo Great Worm. Hostil a quem não é da tribo.",
    "noori": "Bárbara da tribo Great Worm presa nas teias do Eye.",
    "delsephine": "Cultista que traz o dirigível como presente de Klauth.",
    "eigeron": "Jovem gigante das nuvens traído e morto pelo pai, Blagothkus.",
    "iymrith": "Dragoa azul anciã, disfarçada de conselheira na corte dos gigantes da tempestade.",
}


def ajustar(slug: str, a: dict) -> None:
    s = a["system"]
    if slug == "harshnag":
        s["details"]["alignment"] = "Caótico e Bom"
        s["details"]["cr"] = 9
        ca(a, 21)
        pv(a, 204)
        remover(a, "Multiattack")
        machado = achar(a, "Greataxe")
        machado["name"] = "Machado de Gurt (contra humanos, 5d12+7)"
        dano(machado, 3, 12, "slashing")
        for atividade in machado["system"]["activities"].values():
            if atividade.get("type") == "attack":
                atividade["attack"]["flat"] = True
                atividade["attack"]["bonus"] = "11"
        traco(a, slug, "Resistência Lendária (1 por dia)", "Quando falha em um teste de resistência, pode escolher ter sucesso.")
    elif slug == "wormblod":
        pv(a, 90)
    elif slug == "noori":
        pv(a, 67, atual=0)
        a["prototypeToken"]["disposition"] = 0
    elif slug == "moog":
        a["prototypeToken"]["disposition"] = 0
    elif slug == "estatua-eye":
        pv(a, 195, formula="17d12 + 85")
        remover(a, "Multiattack", "Slam", "Slow")
        s["details"]["cr"] = 0
        traco(a, slug, "Detém a esfera", "Anima-se quando a esfera chega ao sul e a empurra de volta, 6 m por rodada.")
    elif slug == "rainha-aranha":
        pv(a, 44)
        s["details"]["cr"] = 2
        s["traits"]["dr"] = {"value": ["cold"], "bypasses": [], "custom": ""}
        traco(a, slug, "Aura gelada", "Quem começa o turno a até 1,5 m sofre 2d4 de frio. A teia dela causa 1d4 de frio por turno.")
    elif slug in ("aranha-gelo", "enxame-aranhas"):
        s["traits"]["dr"] = {"value": ["cold"], "bypasses": [], "custom": ""}
    elif slug == "young-remorhaz":
        pv(a, 98)
        s["details"]["cr"] = 5
        traco(a, slug, "Versão jovem", "Reduza o dano pela metade.")
    elif slug == "crag-cat":
        traco(a, slug, "Camuflagem", "Vantagem em Furtividade em terreno de rocha e neve.")
    elif slug == "yeti":
        s["traits"]["di"] = {"value": ["cold"], "bypasses": [], "custom": ""}
        traco(a, slug, "Olhar paralisante", "Constituição CD 11 ou paralisado até o fim do próximo turno do yeti.")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    faltando = []
    for slug, (base, nome, token, categoria, unico) in ATORES.items():
        imagem = f"{ASSETS}/tokens/{token}.webp" if token else f"{ASSETS}/tokens/boar.webp"
        try:
            ator = monstro(base, slug, imagem, nome, pasta(categoria), unico)
        except ValueError:
            faltando.append(base)
            continue
        ajustar(slug, ator)
        if slug == "delsephine":
            ator["img"] = f"{ASSETS}/art/npcs/a5-5-delsephine-retrato.webp"
        if slug in BIOS:
            bio(ator, f"<p>{BIOS[slug]}</p>")
        if slug in ("harshnag", "krowen", "harthos", "delsephine", "tripulante"):
            ator["prototypeToken"]["disposition"] = 1
        ator["flags"].setdefault(MOD, {})["code"] = slug
        (COMUM / "atores" / f"{slug}.json").write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n",
                                                       encoding="utf-8")
    print(f"{len(ATORES) - len(faltando)} atores; bases não encontradas: {faltando}")


if __name__ == "__main__":
    main()
