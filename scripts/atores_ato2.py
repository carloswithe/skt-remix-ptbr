"""Atores do Ato 2: os 18 PdMs especiais (Apêndice D, p.249-257) e os monstros dos ataques.

Os PdMs partem do Commoner do SRD; as armas são cópias de itens do SRD com o bônus de
ataque do livro fixado. Grava em fonte/_comum/atores/.

Uso:
    python scripts/atores_ato2.py
"""
import json
import sys

from atores import COMUM, achar, ajustar, atributos, bio, ca, dano, item_srd, pv, remover, traco
from documentos import ASSETS, MOD
from ids import doc_id
from srd import monstro

ARMAS = {
    "martelo": ("warhammer", "Martelo de guerra", 1, 8), "besta_pesada": ("heavy-crossbow", "Besta pesada", 1, 10),
    "curta": ("shortsword", "Espada curta", 1, 6), "dardo": ("dart", "Dardo", 1, 4),
    "adaga": ("dagger", "Adaga", 1, 4), "longa": ("longsword", "Espada longa", 1, 8),
    "besta_mao": ("hand-crossbow", "Besta de mão", 1, 6), "malho": ("maul", "Malho", 2, 6),
    "bordao": ("quarterstaff", "Bordão", 1, 6), "maca": ("mace", "Maça", 1, 4), "funda": ("sling", "Funda", 1, 4),
    "grande": ("greatsword", "Espada grande", 2, 6), "estrela": ("morningstar", "Maça estrela", 1, 8),
    "arco": ("shortbow", "Arco curto", 1, 6), "machado": ("battleaxe", "Machado de batalha", 1, 8),
    "rapieira": ("rapier", "Rapieira", 1, 8),
}

# slug: (nome, token, CA, PV, deslocamento, (For,Des,Con,Int,Sab,Car), tendência, armas [(arma, bônus)],
#        perícias, traços, biografia)
PDMS = {
    "augrek": ("Augrek Brighthelm", "augrek-brighthelm", 15, 13, 25, (14, 11, 15, 12, 14, 11), "Leal e Bom",
               [("martelo", 4), ("besta_pesada", 2)], {"ath": 1, "prc": 1},
               [("Resiliência anã", "Vantagem em testes de resistência contra veneno e resistência a dano de veneno.")],
               "Anã do escudo, delegada do xerife. Coração mole, apaixonada por Markham."),
    "sirac": ("Sirac of Suzail", "sirac-of-suzail", 14, 22, 30, (14, 17, 11, 11, 13, 12), "Leal e Bom",
              [("curta", 5), ("dardo", 5)], {"ath": 1, "ins": 1, "sur": 1},
              [("Aparar (reação)", "Soma 2 à CA contra um ataque corpo a corpo que veja.")],
              "Acólito de Torm criado nas ruas de Suzail. Honesto demais. Filho de Artus Cimber."),
    "duvessa": ("Duvessa Shane", "duvessa-shane", 10, 9, 30, (10, 11, 10, 16, 14, 16), "Leal e Bom",
                [("adaga", 2)], {"dec": 1, "ins": 1, "per": 1},
                [("Aparar (reação)", "Soma 2 à CA contra um ataque corpo a corpo que veja.")],
                "Oradora de Bryn Shander, jovem e teimosa, boa negociadora."),
    "markham": ("Markham Southwell", "markham-southwell", 17, 58, 30, (15, 13, 14, 11, 16, 14), "Leal e Bom",
                [("longa", 4), ("besta_pesada", 3)], {"prc": 1, "sur": 1},
                [("Ataques Múltiplos", "Faz dois ataques corpo a corpo.")],
                "Xerife de poucas palavras. Julga pelos atos."),
    "beldora": ("Beldora", "beldora", 12, 18, 30, (10, 14, 10, 16, 12, 16), "Caótico e Bom",
                [("curta", 4), ("besta_mao", 4)], {"dec": 1, "ins": 1, "inv": 1, "prc": 1, "per": 1},
                [("Ocultar e proteger (reação)", "Soma 2 à CA contra um ataque à distância que veja, se não estiver agarrada ou impedida.")],
                "Agente dos Harpers com cara de mendiga. Gosta de mentir um pouco."),
    "baric": ("Sir Baric Nylef", "sir-baric-nylef", 18, 52, 30, (18, 11, 14, 11, 15, 15), "Leal e Bom",
              [("malho", 6), ("besta_pesada", 2)], {"ins": 1, "med": 1, "sur": 1},
              [("Valente", "Vantagem em testes de resistência contra ficar amedrontado.")],
              "Cavaleiro de Tyr da Order of the Gauntlet, caçando o bandido anão Worvil."),
    "shalvus": ("Shalvus Martholio", "shalvus-martholio", 12, 18, 30, (10, 14, 10, 16, 12, 16), "Neutro",
                [("bordao", 2), ("besta_mao", 4)], {"dec": 1, "ins": 1, "inv": 1, "prc": 1, "slt": 1, "ste": 1},
                [("Ataque furtivo (1 por turno)", "2d6 de dano extra com vantagem ou com um aliado a 1,5 m do alvo.")],
                "Pastor e agente Zhentarim que quer Goldenfields para a Black Network. Ama animais."),
    "zi-liang": ("Zi Liang", "zi-liang", 15, 22, 40, (12, 15, 11, 14, 16, 11), "Caótico e Bom",
                 [("bordao", 3), ("funda", 4)], {"acr": 1, "ath": 1, "prc": 1},
                 [("Defesa sem armadura", "A CA inclui Sabedoria."), ("Ataques Múltiplos", "Faz dois ataques corpo a corpo.")],
                 "Devota de Chauntea que patrulha a fazenda nas horas vagas."),
    "miros": ("Miros Xelbrin", "miros-xelbrin", 10, 22, 30, (16, 10, 15, 11, 12, 14), "Neutro e Bom",
              [("maca", 5), ("besta_pesada", 2)], {"itm": 1, "prc": 1},
              [("Abraço de urso", "Ataque +5, 1d4+3 e agarra (CD 13); o alvo sofre 1d4+3 no início de cada turno de Miros enquanto agarrado.")],
              "Estalajadeiro, ex-atração de circo chamada de o Yeti."),
    "naxene": ("Naxene Drathkala", "naxene-drathkala", 10, 27, 30, (8, 11, 11, 17, 12, 11), "Neutro e Bom",
               [("bordao", 1)], {"arc": 1, "his": 1}, [],
               "Maga da Watchful Order de Waterdeep. Esperta demais para estar errada."),
    "oren": ("Oren Yogilvy", "oren-yogilvy", 11, 9, 25, (8, 13, 12, 11, 10, 16), "Caótico e Bom",
             [("adaga", 3)], {"prc": 1, "prf": 2, "per": 1},
             [("Sortudo", "Rola de novo um 1 natural em ataque, teste ou resistência."),
              ("Agilidade halfling", "Pode atravessar o espaço de criaturas maiores."),
              ("Resiliência dos robustos", "Vantagem contra veneno e resistência a dano de veneno.")],
             "Halfling cantor e beberrão. É quem dá o alarme em Goldenfields."),
    "darathra": ("Darathra Shendrel", "darathra-shendrel", 14, 52, 30, (16, 11, 14, 11, 11, 15), "Leal e Bom",
                 [("grande", 5), ("besta_pesada", 2)], {"his": 1, "itm": 1, "inv": 1, "prc": 1, "per": 1},
                 [("Valente", "Vantagem contra ficar amedrontada."), ("Ataques Múltiplos", "Faz dois ataques corpo a corpo.")],
                 "Lorde Protetora de Triboar e agente secreta dos Harpers. Não recua."),
    "darz": ("Darz Helgar", "darz-helgar", 12, 27, 30, (15, 15, 12, 10, 11, 11), "Neutro",
             [("curta", 4), ("funda", 4)], {"itm": 1, "slt": 1, "ste": 1},
             [("Ataque furtivo (1 por turno)", "2d6 de dano extra com vantagem ou com um aliado a 1,5 m do alvo.")],
             "Ex-ladrão da Guilda de Xanathar, hoje zelador do acampamento."),
    "narth": ("Narth Tezrin", "narth-tezrin", 12, 18, 30, (10, 15, 10, 12, 14, 16), "Caótico e Bom",
              [("curta", 4), ("besta_mao", 4)], {"ins": 1, "inv": 1, "prc": 1, "per": 1},
              [("Ação ardilosa", "Usa a ação bônus para Disparada, Desengajar ou Esconder.")],
              "Comerciante de Triboar."),
    "urgala": ("Urgala Meltimer", "urgala-meltimer", 12, 58, 30, (16, 13, 14, 12, 14, 13), "Neutro",
               [("estrela", 5), ("arco", 3)], {"ath": 1, "itm": 1},
               [("Ataques Múltiplos", "Dois ataques com a maça estrela ou o arco."),
                ("Matadora de gigantes", "Ataques com arma contra gigantes causam 2d6 a mais.")],
               "Aventureira aposentada, dona da estalagem Escudo Nortenho. Desconfia de aventureiros."),
    "othovir": ("Othovir", "othovir", 10, 16, 30, (11, 10, 13, 12, 14, 16), "Leal e Neutro",
                [("rapieira", 2)], {"dec": 1, "ins": 1, "per": 1},
                [("Aparar (reação)", "Soma 2 à CA contra um ataque corpo a corpo que veja."),
                 ("Magias fora do SRD", "Também conhece blade ward e witch bolt.")],
                "Seleiro talentoso que não fala da família."),
    "ghelryn": ("Ghelryn Foehammer", "ghelryn-foehammer", 14, 30, 25, (18, 7, 17, 10, 11, 11), "Leal e Bom",
                [("machado", 6)], {"ath": 1, "itm": 1, "prc": 1},
                [("Ataques Múltiplos", "Dois ataques com o machado."),
                 ("Matador de gigantes", "Ataques com arma contra gigantes causam 2d6 a mais.")],
                "Ferreiro anão que odeia orcs e gigantes."),
}

MAGIAS = {
    "naxene": (9, "int", (4, 3, 3), ["fire-bolt", "light", "mage-hand", "prestidigitation", "mage-armor",
                                      "magic-missile", "shield", "misty-step", "suggestion", "fly", "lightning-bolt"]),
    "othovir": (2, "cha", (3,), ["fire-bolt", "message", "prestidigitation", "mage-armor", "thunderwave"]),
}

# slug, base SRD, nome, token, categoria, único
MONSTROS_ATO2 = [
    ("frost-giant", "frost-giant", "Frost Giant", "frost-giant", "Gigantes", False),
    ("drufi", "frost-giant", "Drufi", "frost-giant", "PdMs", True),
    ("winter-wolf", "winter-wolf", "Winter Wolf", "winter-wolf", "Bestas e monstros", False),
    ("hill-giant", "hill-giant", "Hill Giant", "hill-giant", "Gigantes", False),
    ("lob", "hill-giant", "Lob", "hill-giant", "PdMs", True),
    ("ogg", "hill-giant", "Ogg", "hill-giant", "PdMs", True),
    ("bugbear", "bugbear", "Bugbear", "bugbear", "Humanoides", False),
    ("fire-giant", "fire-giant", "Fire Giant", "fire-giant", "Gigantes", False),
    ("ildmane", "fire-giant", "Ildmane", "fire-giant", "PdMs", True),
    ("okssort", "fire-giant", "Okssort", "fire-giant", "PdMs", True),
    ("orog", "veteran", "Orog", "orog", "Humanoides", False),
    ("orc-comum", "orc", "Orc", "orc", "Humanoides", False),
    ("axe-beak", "axe-beak", "Axe Beak", "axe-beak", "Bestas e monstros", False),
    ("magmin", "magmin", "Magmin", "magmin", "Elementais e construtos", False),
    ("hobgoblin", "hobgoblin", "Hobgoblin", "hobgoblin", "Humanoides", False),
    ("guarda", "guard", "Guarda", "guard", "Humanoides", False),
    ("veterano", "veteran", "Veterano", "veteran", "Humanoides", False),
    ("nobre", "noble", "Nobre", "noble", "Humanoides", False),
    ("batedor", "scout", "Batedor", "scout", "Humanoides", False),
    ("awakened-shrub", "awakened-shrub", "Awakened Shrub", "awakened-shrub", "Bestas e monstros", False),
    ("awakened-tree", "awakened-tree", "Awakened Tree", "awakened-tree", "Bestas e monstros", False),
    ("lifferlas", "awakened-tree", "Lifferlas", "lifferlas", "PdMs", True),
    ("warhorse", "warhorse", "Warhorse", "warhorse", "Bestas e monstros", False),
    ("strog", "veteran", "Strog Thunderblade", "veteran", "PdMs", True),
    ("ellardin", "priest", "Abade Ellardin Darovik", "priest", "PdMs", True),
    ("naymar", "fire-giant", "Naymar", None, "PdMs", True),
    ("allyaia", "fire-giant", "Allyaia", None, "PdMs", True),
]


def pasta(categoria: str) -> str:
    return doc_id("folder", f"ator|ato2|{categoria}")


def gravar(slug: str, ator: dict) -> None:
    ator["flags"].setdefault(MOD, {})["code"] = slug
    (COMUM / "atores" / f"{slug}.json").write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8")


def arma(slug: str, chave: str, bonus: int) -> dict:
    arquivo, nome, numero, dado = ARMAS[chave]
    item = item_srd("items/weapon", arquivo, slug, nome)
    item["system"]["equipped"] = True
    dano(item, numero, dado)
    for atividade in item["system"]["activities"].values():
        if atividade.get("type") == "attack":
            atividade["attack"]["flat"] = True
            atividade["attack"]["bonus"] = str(bonus)
    return item


def pdm(slug: str) -> dict:
    nome, token, defesa, vida, desloc, valores, tendencia, armas, pericias, tracos, texto = PDMS[slug]
    a = monstro("commoner", slug, f"{ASSETS}/tokens/{token}.webp", nome, pasta("PdMs"), True)
    remover(a, *[i["name"] for i in a["items"]])
    ca(a, defesa)
    pv(a, vida)
    atributos(a, **dict(zip(("str", "dex", "con", "int", "wis", "cha"), valores)))
    s = a["system"]
    s["details"]["alignment"] = tendencia
    s["details"]["cr"] = 1
    s["attributes"]["movement"]["walk"] = desloc
    for chave, grau in pericias.items():
        s.setdefault("skills", {}).setdefault(chave, {})["value"] = grau
    a["items"] += [arma(slug, c, b) for c, b in armas]
    for titulo, descricao in tracos:
        traco(a, slug, titulo, descricao)
    if slug in MAGIAS:
        nivel, atributo, vagas, magias = MAGIAS[slug]
        s["attributes"]["spellcasting"] = atributo
        s["details"]["spellLevel"] = nivel
        for i, quantidade in enumerate(vagas, 1):
            s.setdefault("spells", {})[f"spell{i}"] = {"value": quantidade, "override": quantidade}
        for magia in magias:
            item = item_srd("spells", magia, slug)
            item["system"]["preparation"] = {"mode": "prepared", "prepared": True}
            a["items"].append(item)
    bio(a, f"<p>{texto}</p>")
    a["prototypeToken"]["disposition"] = 1
    return a


def ajustar_monstro(slug: str, a: dict) -> None:
    s = a["system"]
    if slug == "orog":
        s["details"]["cr"] = 2
        pv(a, 42, formula="5d8 + 20")
        traco(a, slug, "Agressivo", "Como ação bônus, avança até o deslocamento em direção a um inimigo que veja.")
    elif slug == "drufi":
        bio(a, "<p>Líder do ataque a Bryn Shander. Procura Artus Cimber e o Ring of Winter.</p>")
        traco(a, slug, "Trombeta de presa de mamute", "Como ação, sopra a trombeta, ouvida a 1,6 km. Vale 750 po.")
    elif slug in ("lob", "ogg"):
        bio(a, "<p>Um dos maridos que Chief Guh mandou buscar comida. Pouco juízo.</p>")
        traco(a, slug, "Rende-se", "Com 15 pontos de vida ou menos, o gigante se rende.")
        soco = item_srd("items/weapon", "club", slug, "Ataque desarmado (dois por ação)")
        soco["system"]["equipped"] = True
        dano(soco, 3, 4, "bludgeoning")
        soco["system"]["range"]["reach"] = 10
        a["items"].append(soco)
    elif slug == "ildmane":
        traco(a, slug, "Bastão do Vonindod", "Guia a portadora até fragmentos do colosso.")
    elif slug in ("naymar", "allyaia"):
        ajustar("alitook", a)
        bio(a, "<p>Gigante do deserto que caça cabeças de gigantes para a Emira.</p>")
    elif slug == "strog":
        bio(a, "<p>Capitão da guarda de Goldenfields, meio-orc, acomodado e simpático.</p>")
    elif slug == "ellardin":
        bio(a, "<p>Abade de Goldenfields, fortaleza do Emerald Enclave.</p>")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for slug in PDMS:
        if slug != "lifferlas":
            gravar(slug, pdm(slug))
    for slug, base, nome, token, categoria, unico in MONSTROS_ATO2:
        imagem = (f"{ASSETS}/tokens/{token}.webp" if token
                  else f"{ASSETS}/tokens/z-01-gigante-deserto-guerreiro-token.webp")
        ator = monstro(base, slug, imagem, nome, pasta(categoria), unico)
        ajustar_monstro(slug, ator)
        if slug in ("lifferlas", "strog", "ellardin", "guarda"):
            ator["prototypeToken"]["disposition"] = 1
        if slug == "lifferlas":
            bio(ator, "<p>Árvore despertada por um druida do Emerald Enclave. Protege as crianças de Goldenfields.</p>")
        gravar(slug, ator)
    print(f"{len(PDMS) - 1} PdMs especiais e {len(MONSTROS_ATO2)} monstros e figurantes")


if __name__ == "__main__":
    main()
