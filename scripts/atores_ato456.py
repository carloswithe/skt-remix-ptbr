"""Atores dos Atos 4, 5 e 6: lordes em três versões, aliados, PdMs do Turbilhão e criaturas do deserto.

Mudanças dos lordes e dos PdMs: livro p.142, 155, 167, 186, 194, 209-224 e suplemento p.11 e 14.
Criaturas do deserto: versões próprias do documento 01, seção 11.5.

Uso:
    python scripts/atores_ato456.py
"""
import copy
import json
import sys

from atores import COMUM, achar, atributos, bio, ca, dano, item_srd, pv, remover, traco
from documentos import ASSETS, MOD, stats
from ids import doc_id
from srd import MONSTROS, monstro


def pasta(ato: int, categoria: str) -> str:
    return doc_id("folder", f"ator|ato{ato}|{categoria}")


def imagem(token: str) -> str:
    return f"{ASSETS}/tokens/{token}.webp"


DESERTO = "z-01-gigante-deserto-guerreiro-token"


def criar(slug, base, nome, token, ato, categoria, unico=True, lado=0, texto=None):
    a = monstro(base, slug, imagem(token), nome, pasta(ato, categoria), unico)
    a["prototypeToken"]["disposition"] = lado if lado is not None else -1
    if texto:
        bio(a, f"<p>{texto}</p>")
    a["flags"].setdefault(MOD, {})["code"] = slug
    return a


def alinhamento(a, valor):
    a["system"]["details"]["alignment"] = valor


def nd(a, valor):
    a["system"]["details"]["cr"] = valor


def golpe(a, antigo, novo, numero, dado, tipo, bonus=None):
    """Renomeia a arma, troca o dado e, se houver, fixa o bônus total de ataque."""
    item = achar(a, antigo)
    item["name"] = novo
    dano(item, numero, dado, tipo)
    if bonus is not None:
        for atividade in item["system"]["activities"].values():
            if atividade.get("type") == "attack":
                atividade["attack"]["flat"] = True
                atividade["attack"]["bonus"] = str(bonus)
    return item


def resistir(a, chave, *tipos):
    a["system"]["traits"][chave] = {"value": list(tipos), "bypasses": [], "custom": ""}


def magias(a, slug, nomes, atributo, nivel, vagas):
    s = a["system"]
    s["attributes"]["spellcasting"] = atributo
    s["details"]["spellLevel"] = nivel
    for n, quantas in enumerate(vagas, 1):
        s.setdefault("spells", {})[f"spell{n}"] = {"value": quantas, "override": quantas}
    for magia in nomes:
        item = item_srd("spells", magia, slug)
        item["system"]["preparation"] = {"mode": "prepared", "prepared": True}
        a["items"].append(item)


# ---------------------------------------------------------------- criaturas do deserto

def gigante_deserto(slug, nome, ato=4, categoria="Gigantes", unico=False, texto=None, lado=-1):
    a = criar(slug, "stone-giant", nome, DESERTO, ato, categoria, unico, lado, texto)
    remover(a, "Rock Catching", "Stone Camouflage", "Multiattack")
    ca(a, 17)
    pv(a, 175, formula="")
    nd(a, 9)
    alinhamento(a, "Neutro")
    a["system"]["attributes"]["movement"]["walk"] = 40
    resistir(a, "dr", "fire")
    golpe(a, "Greatclub", "Cimitarra", 4, 8, "slashing")
    golpe(a, "Rock", "Pedra", 4, 10, "bludgeoning")
    traco(a, slug, "Ataques Múltiplos", "Dois ataques com a cimitarra.")
    traco(a, slug, "Areia que esconde", "Vantagem para se esconder na areia.")
    traco(a, slug, "Rajada de areia (recarga 5-6)",
          "Criaturas a até 3 m fazem Constituição CD 16 ou ficam cegas até o fim do próximo turno do gigante.")
    return a


def deserto():
    saida = {"desert-giant": gigante_deserto("desert-giant", "Gigante do Deserto"),
             "calamed": gigante_deserto("calamed", "Calamed", categoria="PdMs", unico=True, lado=0,
                                        texto="Marido de Ayla. Oferece ajudar o grupo a chegar até ela se prometerem matá-la."),
             "ulmay": gigante_deserto("ulmay", "Ulmay", categoria="PdMs", unico=True, lado=0,
                                      texto="Erudito descontente. Não ataca: pergunta, oferece comida e conta o que sabe.")}
    pv(saida["calamed"], 200)
    atributos(saida["calamed"], int=15, cha=16)
    saida["calamed"]["prototypeToken"]["disposition"] = 0

    a = criar("corpse-mound", "shambling-mound", "Monte de Cadáveres", "mummy", 4, "Mortos-vivos", False, -1)
    remover(a, "Multiattack", "Engulf", "Lightning Absorption")
    ca(a, 13), pv(a, 150), nd(a, 8), atributos(a, str=22)
    a["system"]["details"]["type"]["value"] = "undead"
    resistir(a, "di", "poison"), resistir(a, "dr", "necrotic"), resistir(a, "dv", "radiant")
    golpe(a, "Slam", "Pancada", 3, 8, "bludgeoning")
    traco(a, "corpse-mound", "Ataques Múltiplos", "Duas pancadas. Se as duas acertarem, o alvo fica agarrado (CD 16).")
    saida["corpse-mound"] = a

    a = criar("dust-thirster", "ghoul", "Sedento de Pó", "skeleton", 4, "Mortos-vivos", False, -1)
    remover(a, "Bite")
    ca(a, 13), pv(a, 45), nd(a, 2)
    golpe(a, "Claws", "Garras", 1, 8, "slashing")
    traco(a, "dust-thirster", "Sede",
          "Dois ataques com as garras. Se os dois acertarem, Constituição CD 12 ou o máximo de PV cai em 4 até um descanso longo.")
    saida["dust-thirster"] = a

    a = criar("oozasis", "black-pudding", "Oozasis", "black-pudding", 4, "Bestas e monstros", True, -1)
    remover(a, "Corrosive Form", "Split", "Amorphous", "Spider Climb")
    ca(a, 8), pv(a, 168), nd(a, 8), atributos(a, str=20)
    a["system"]["attributes"]["movement"]["walk"] = 10
    resistir(a, "di", "poison", "psychic")
    golpe(a, "Pseudopod", "Pseudópode", 3, 8, "acid")
    traco(a, "oozasis", "Falso oásis", "Parece água parada. Dois pseudópodes por turno. Não persegue além da sala.")
    traco(a, "oozasis", "Engolfar", "Criaturas Médias: Destreza CD 15 ou engolfadas.")
    saida["oozasis"] = a

    a = criar("desert-mummy", "mummy-lord", "Múmia de Gigante do Deserto", "mummy", 4, "Mortos-vivos", True, -1)
    remover(a, *[i["name"] for i in a["items"]])
    ca(a, 16), pv(a, 219), nd(a, 11)
    atributos(a, str=29, dex=8, con=24, int=6, wis=18, cha=18)
    a["system"]["traits"]["size"] = "huge"
    a["prototypeToken"].update(width=3, height=3)
    a["system"]["resources"] = {"legact": {"value": 0, "max": 0}, "legres": {"value": 0, "max": 0},
                                "lair": {"value": False, "initiative": None}}
    a["system"]["attributes"]["spellcasting"] = ""
    resistir(a, "di", "fire", "necrotic", "poison")
    punho = item_srd("items/weapon", "greatclub", "desert-mummy", "Punho putrefato (6d6+9 mais 3d6 necrótico)")
    punho["system"]["equipped"] = True
    dano(punho, 6, 6, "bludgeoning")
    a["items"].append(punho)
    traco(a, "desert-mummy", "Passo do ermo", "Ignora terreno difícil de areia, cascalho ou pedra.")
    traco(a, "desert-mummy", "Ataques Múltiplos",
          "Usa o Olhar Terrível e faz um ataque com o punho (+13, alcance 3 m). Quem for atingido faz Constituição CD 19 ou é amaldiçoado com a podridão da múmia: não recupera PV e perde 3d6 do máximo a cada 24 horas.")
    traco(a, "desert-mummy", "Olhar Terrível",
          "Uma criatura a até 18 m: Sabedoria CD 16 ou amedrontada até o fim do próximo turno da múmia. Falha por 5 ou mais também paralisa.")
    saida["desert-mummy"] = a

    a = criar("erlin", "storm-giant", "Erlin the Great (Jotun)", DESERTO, 4, "PdMs", True, 0,
              "Jotun aprisionado há milênios. Não é para ser enfrentado: se for solto, o jogo é de fuga e negociação.")
    remover(a, "Greatsword", "Rock", "Multiattack", "Lightning Strike")
    ca(a, 20), pv(a, 407), nd(a, 22), atributos(a, str=30)
    a["system"]["attributes"]["movement"]["walk"] = 50
    a["system"]["traits"]["size"] = "grg"
    a["prototypeToken"].update(width=4, height=4)
    a["system"]["resources"] = {"legact": {"value": 2, "max": 2}, "legres": {"value": 3, "max": 3},
                                "lair": {"value": False, "initiative": None}}
    punho = item_srd("items/weapon", "greatclub", "erlin", "Punho (alcance 6 m)")
    punho["system"]["equipped"] = True
    dano(punho, 6, 10, "bludgeoning")
    a["items"].append(punho)
    traco(a, "erlin", "Ataques Múltiplos", "Dois ataques de punho (+17).")
    traco(a, "erlin", "Pisão (recarga 5-6)", "Raio de 9 m: Força CD 23 ou 10d10 de dano e caído.")
    traco(a, "erlin", "Resistência Lendária (3 por dia) e 2 ações lendárias", "Ações lendárias: um punho ou deslocar-se.")
    saida["erlin"] = a

    a = criar("farragut", "adult-copper-dragon", "Farragut", "copper-dragon", 4, "Dragões", True, 1,
              "Dragão de cobre preso por seis correntes (50 PV, CA 19). Conhece as palavras do ritual. Aliado.")
    a["system"]["attributes"]["hp"]["value"] = 20
    saida["farragut"] = a
    return saida


# ---------------------------------------------------------------- lordes em três versões

COVIL = {
    "guh": "O salão treme: cada criatura no chão que não seja gigante faz Força CD 15 ou fica caída.",
    "kayalithica": "Uma estalactite despenca sobre um ponto à vista: Destreza CD 15 ou 3d10 de concussão.",
    "storvald": "Rajada gélida num cone de 9 m: Constituição CD 16 ou 3d6 de frio e metade do deslocamento até o próximo turno.",
    "zalto": "Jorro de metal derretido numa área de 3 m: Destreza CD 16 ou 4d6 de fogo, metade em caso de sucesso.",
    "sansuri": "Névoa densa enche uma esfera de 6 m de raio até a próxima iniciativa 20.",
    "ayla": "Redemoinho de areia numa área de 3 m: Constituição CD 15 ou cega até o fim do próximo turno.",
}


def guh():
    a = criar("guh", "hill-giant", "Chief Guh", "chief-guh", 4, "PdMs", True, -1,
              "Chefe dos gigantes da colina. Come para crescer na Ordning. Vive recostada numa carroça. "
              "Se os subordinados caem, troca a concha pela vida.")
    pv(a, 160), ca(a, 9), atributos(a, dex=1)
    a["system"]["attributes"]["movement"]["walk"] = 0
    return a


def kayalithica():
    a = criar("kayalithica", "stone-giant", "Thane Kayalithica", "thane-kayalithica", 4, "PdMs", True, -1,
              "Chefe dos gigantes de pedra. Quer derrubar as cidades para que o mundo volte a ser um sonho.")
    pv(a, 170), atributos(a, cha=14), alinhamento(a, "Neutro e Mau")
    item = achar(a, "Greatclub")
    item["name"] = "Clava grande de adamantina"
    a["system"]["attributes"]["senses"]["tremorsense"] = 30
    magias(a, "kayalithica", ["meld-into-stone", "stone-shape", "stoneskin"], "wis", 7, ())
    traco(a, "kayalithica", "Olach Morrah",
          "Sentido sísmico 9 m. Sem componentes materiais: 3 por dia mesclar-se às rochas e moldar rocha; 1 por dia pele de pedra e parar o tempo (conferir p.148).")
    traco(a, "kayalithica", "Animar o fossilizado (1 na aventura)",
          "Ação: um gigante fossilizado da câmara vira um golem de pedra enorme com 195 PV.")
    return a


def storvald():
    a = criar("storvald", "frost-giant", "Jarl Storvald", "jarl-storvald", 4, "PdMs", True, -1,
              "Jarl dos gigantes do gelo. Caça o Ring of Winter pelos mares. Usa uma blood stone numa corrente.")
    pv(a, 189), atributos(a, wis=16, cha=16)
    magias(a, "storvald", ["hunters-mark", "jump", "locate-animals-or-plants", "locate-object", "water-breathing",
                           "water-walk"], "wis", 9, (4, 3, 2))
    traco(a, "storvald", "Blood stone", "Pedra presa a uma corrente no pescoço (ver Apêndice B do livro).")
    return a


def zalto():
    a = criar("zalto", "fire-giant", "Duke Zalto", "duke-zalto", 4, "PdMs", True, -1,
              "Duque dos gigantes do fogo. Quer reconstruir o Vonindod, o colosso que mata dragões.")
    pv(a, 221), atributos(a, int=14), resistir(a, "dr", "lightning")
    golpe(a, "Greatsword", "Martelo de ferro (a cabeça é uma gaiola)", 6, 6, "bludgeoning", 11)
    traco(a, "zalto", "Anel de resistência a relâmpago", "Resistência a dano de relâmpago.")
    traco(a, "zalto", "Prisioneiro de Zalto", "A cabeça oca do martelo pode confinar uma criatura Média (ver p.186).")
    return a


def sansuri():
    a = criar("sansuri", "cloud-giant", "Countess Sansuri", "countess-sansuri", 4, "PdMs", True, -1,
              "Condessa dos gigantes das nuvens. Quer a magia dracônica perdida. Abaixo de meia vida, voa para a torre "
              "(áreas 31 a 33); vencida, negocia a concha.")
    alinhamento(a, "Neutro e Mau"), atributos(a, int=16), nd(a, 11)
    achar(a, "Morningstar")["name"] = "Lança (duas mãos)"
    magias(a, "sansuri", ["mending", "mage-hand", "message", "prestidigitation", "ray-of-frost", "shield",
                          "identify", "magic-missile", "unseen-servant", "invisibility", "gust-of-wind",
                          "arcane-lock", "hypnotic-pattern", "lightning-bolt", "haste", "stoneskin", "ice-storm",
                          "arcane-hand", "wall-of-force", "globe-of-invulnerability", "arcane-sword"],
           "int", 13, (4, 3, 3, 3, 2, 1, 1))
    return a


def ayla():
    a = gigante_deserto("ayla", "Emira Ayla Zeif", categoria="PdMs", unico=True,
                        texto="Emira dos gigantes do deserto. Acredita que só o conhecimento é poder. Luta até a morte.")
    pv(a, 217), atributos(a, int=17, cha=18), alinhamento(a, "Neutro e Mau")
    achar(a, "Cimitarra")["name"] = "Falchion flame tongue (+2d6 de fogo)"
    traco(a, "ayla", "Flame tongue", "Em um acerto, a falchion causa 2d6 de dano de fogo a mais.")
    traco(a, "ayla", "Ritual", "Se estiver viva e entoando no fim do 5º round, a cela da área 19 se abre.")
    return a


LORDES = {"guh": guh, "kayalithica": kayalithica, "storvald": storvald, "zalto": zalto, "sansuri": sansuri,
          "ayla": ayla}


def versoes():
    saida = {}
    for chave, fazer in LORDES.items():
        base = fazer()
        for versao in ("n8", "n10", "n12"):
            slug = f"{chave}-{versao}"
            a = copy.deepcopy(base)
            a["_id"] = doc_id("actor", slug)
            a["name"] = f"{base['name']} ({versao})"
            a["prototypeToken"]["name"] = base["name"]
            a["flags"][MOD]["code"] = slug
            if versao != "n8":
                a["system"].setdefault("resources", {})["lair"] = {"value": True, "initiative": 20}
                traco(a, slug, "Ação de covil (1 por rodada, iniciativa 20)", COVIL[chave])
            if versao == "n12":
                maximo = round(a["system"]["attributes"]["hp"]["max"] * 1.25)
                pv(a, maximo)
                a["system"]["resources"]["legres"] = {"value": 1, "max": 1}
                a["system"]["resources"]["legact"] = {"value": 1, "max": 1}
                traco(a, slug, "Resistência Lendária (1 por dia)",
                      "Quando falha em um teste de resistência, pode escolher ter sucesso.")
                traco(a, slug, "Ação lendária (1 por rodada)",
                      "No fim do turno de outra criatura: um ataque de arma ou mover-se até metade do deslocamento.")
                if chave == "guh":
                    ca(a, 13)
                    atributos(a, dex=8)
                    a["system"]["attributes"]["movement"]["walk"] = 40
                    traco(a, slug, "Esmagar", "Guh se levanta da carroça. Ação: criaturas a até 3 m fazem Destreza CD 15 "
                                              "ou sofrem 3d8+5 de concussão e caem.")
                if chave == "kayalithica":
                    traco(a, slug, "Tremor do primordial (1 por dia)",
                          "Ação: criaturas no chão a até 9 m fazem Destreza CD 16 ou sofrem 4d8 de concussão e caem.")
            saida[slug] = a
    return saida


# ---------------------------------------------------------------- aliados e tenentes dos covis

def covis():
    saida = {}

    def novo(slug, base, nome, token, categoria="PdMs", lado=-1, unico=True, texto=None):
        saida[slug] = criar(slug, base, nome, token, 4, categoria, unico, lado, texto)
        return saida[slug]

    novo("slub", "hill-giant", "Slub", "hill-giant")
    novo("exilada", "hill-giant", "Giganta exilada", "hill-giant", "Gigantes", 1, False)
    novo("gryhawk", "tribal-warrior", "Gryhawk (Blue Bear)", "tribal-warrior", lado=0,
         texto="Prisioneiro Uthgardt que espiona para Kayalithica.")
    novo("otyugh", "otyugh", "Otyugh", "otyugh", "Bestas e monstros", unico=False)
    novo("boar", "boar", "Javali", "boar", "Bestas e monstros", unico=False)
    novo("hobgoblin", "hobgoblin", "Hobgoblin", "hobgoblin", "Humanoides", unico=False)

    a = novo("hydia", "gladiator", "Hydia Moonmusk", "hydia-moonmusk",
             texto="Líder dos Blue Bear no desfiladeiro, filha do grande chefe. Carrega três lanças.")
    alinhamento(a, "Caótico e Mau")
    novo("cave-bear", "polar-bear", "Urso das cavernas", "polar-bear", "Bestas e monstros", unico=False)
    novo("rust-monster", "rust-monster", "Rust Monster", "rust-monster", "Bestas e monstros", unico=False)
    novo("roper", "roper", "Roper", "roper", "Bestas e monstros", unico=False)
    novo("piercer", "darkmantle", "Piercer", "piercer", "Bestas e monstros", unico=False)
    novo("golem-pedra", "stone-golem", "Golem de pedra (fossilizado)", "stone-golem", "Elementais e construtos",
         unico=False)
    novo("roc-desfiladeiro", "roc", "Roca do desfiladeiro", "bloodhawk", "Bestas e monstros", unico=False)
    novo("dissidente", "stone-giant", "Gigante de pedra dissidente", "stone-giant", "Gigantes", 1, False)

    novo("isendraug", "adult-white-dragon", "Isendraug", "white-dragon", "Dragões",
         texto="Dragoa branca do campanário do templo de Thrym. Luta sob ameaça aos ovos. Abaixo de meia vida, foge pela água.")
    a = novo("cryovain", "adult-white-dragon", "Cryovain", "white-dragon", "Dragões",
             texto="Acorrentado ao Krigvind. A palavra de comando que solta as correntes é uvenfetter.")
    novo("nilraun", "mage", "Nilraun Dhaerlost", "mage", lado=0,
         texto="Mago Zhentarim a serviço do jarl. Conhece a palavra de comando e trai quando convier.")
    novo("ice-mephit", "ice-mephit", "Mephit de gelo", "ice-mephit", "Elementais e construtos", unico=False)

    novo("brimskarda", "fire-giant", "Duchess Brimskarda", "duchess-briskarda",
         texto="Esposa de Zalto. Ataca intrusos à vista.")
    novo("grishild", "fire-giant", "Grishild", "fire-giant", texto="Filha de Zalto.")
    novo("brazalt", "fire-giant", "Brazalt", "fire-giant", texto="Filho de Zalto.")
    a = novo("kartha-kaya", "veteran", "Chefe Kartha-Kaya", "yakfolk",
             texto="Chefe do povo iaque. A cortesia esconde a crueldade. Empunha uma espada língua de fogo (+2d6).")
    pv(a, 70), nd(a, 4)
    traco(a, "kartha-kaya", "Língua de fogo", "Com a espada em chamas, +2d6 de fogo no acerto.")
    novo("iaque-guerreiro", "veteran", "Guerreiro iaque", "yakfolk", "Humanoides", unico=False)
    novo("iaque-sacerdote", "priest", "Sacerdote iaque", "yakfolk", "Humanoides", unico=False)
    novo("salamandra", "salamander", "Salamandra", "salamander", "Elementais e construtos", unico=False)
    novo("hell-hound", "hell-hound", "Hell Hound", "hell-hound", "Bestas e monstros", unico=False)
    novo("iron-golem", "iron-golem", "Iron Golem", "iron-golem", "Elementais e construtos", unico=False)
    novo("smoke-mephit", "magma-mephit", "Mephit de fumaça", "smoke-mephit", "Elementais e construtos", unico=False)
    novo("drow-xorlarrin", "mage", "Drow Xorlarrin", "drow-mage", "Humanoides", unico=False)
    a = novo("maegera", "fire-elemental", "Maegera, the Dawn Titan", "maegera-the-dawn-titan",
             "Elementais e construtos", texto="Primordial do fogo preso num frasco de ferro (Apêndice C, p.243).")
    remover(a, "Multiattack", "Fire Form", "Illumination", "Water Susceptibility")
    ca(a, 16), pv(a, 341, formula="22d20 + 110"), nd(a, 23)
    atributos(a, str=21, dex=22, con=20, int=10, wis=10, cha=19)
    a["system"]["attributes"]["movement"]["walk"] = 50
    a["system"]["traits"]["size"] = "grg"
    a["prototypeToken"].update(width=4, height=4)
    resistir(a, "di", "fire", "poison")
    golpe(a, "Touch", "Pancada (+12, alcance 4,5 m)", 3, 6, "bludgeoning", 12)
    traco(a, "maegera", "Aura flamejante",
          "No começo do turno de Maegera, criaturas a até 9 m sofrem 10d6 de fogo. Armas não mágicas que o acertam são destruídas.")
    traco(a, "maegera", "Magia inata e resistência", "Bola de fogo à vontade (CD 19). Vantagem contra magias.")

    a = novo("felgolos", "adult-bronze-dragon", "Felgolos", "bronze-dragon", "Dragões", 1,
             texto="Dragão de bronze acorrentado e ferido. Trapalhão e leal a quem o solta.")
    a["system"]["attributes"]["hp"]["value"] = 160
    novo("cressaro", "cloud-giant", "Cressaro", "cloud-giant", lado=0, texto="Castelão de Sansuri. Pode negociar.")
    novo("thullen", "cloud-giant", "Count Thullen", "cloud-giant", lado=0,
         texto="Marido de Sansuri. Pode negociar.")
    novo("grifo-armaal", "griffon", "Grifo de Lyn Armaal", "griffin", "Bestas e monstros", unico=False)
    novo("simulacro", "commoner", "Simulacro de aarakocra", "aarakocra-simulacra", "Elementais e construtos",
         unico=False)
    pv(saida["simulacro"], 6)
    novo("water-elemental", "water-elemental", "Water Elemental", "water-elemental", "Elementais e construtos",
         unico=False)
    novo("giant-scorpion", "giant-scorpion", "Giant Scorpion", "death-dog", "Bestas e monstros", unico=False)
    return saida


# ---------------------------------------------------------------- Turbilhão, Grande Dama, Morkoth e covil

def mar():
    saida = {}

    def novo(slug, base, nome, token, categoria="PdMs", lado=0, unico=True, texto=None):
        saida[slug] = criar(slug, base, nome, token, 5, categoria, unico, lado, texto)
        return saida[slug]

    a = novo("serissa", "storm-giant", "Princess Serissa", "serissa", texto="Regente de Turbilhão. Quer o pai de volta.")
    pv(a, 200), ca(a, 14)
    golpe(a, "Greatsword", "Martelo de mastro", 6, 6, "bludgeoning", 14)
    traco(a, "serissa", "Cetro de Korolnor", "Com o cetro, pode ativar os poderes do Trono do Crânio de Dragão.")
    a = novo("uthor", "storm-giant", "Imperator Uthor", "storm-giant", texto="Tio de Serissa, comanda a guarnição.")
    pv(a, 272)
    golpe(a, "Greatsword", "Tridente de comandar peixes (3d8 com duas mãos)", 3, 6, "piercing", 14)
    novo("mirran", "storm-giant", "Princess Mirran", "mirran",
         texto="Irmã de Serissa. Matá-la sem prova é vitória de Iymrith. Mudanças de ficha: p.209 (conferir).")
    novo("nym", "storm-giant", "Princess Nym", "nym",
         texto="Irmã de Serissa. Matá-la sem prova é vitória de Iymrith. Mudanças de ficha: p.209 (conferir).")
    a = novo("iymrith-gigante", "storm-giant", "Iymrith (forma de gigante)", "storm-giant",
             texto="A conselheira da corte. Mantém PV, perícias e Resistência Lendária de dragoa anciã (p.241). "
                   "Revelada, foge para o covil.")
    pv(a, 481)
    a["system"]["resources"] = {"legres": {"value": 3, "max": 3}, "legact": {"value": 0, "max": 0},
                                "lair": {"value": False, "initiative": None}}
    traco(a, "iymrith-gigante", "Resistência Lendária (3 por dia)", "Mantida na forma de gigante.")
    for slug, base, nome, token, texto in (
            ("vaal", "cloud-giant", "Count Vaal", "vaal", "Conde dos gigantes das nuvens, neutro e mau."),
            ("tartha", "fire-giant", "Duchess Tartha", "fire-giant", "Duquesa dos gigantes do fogo, leal e má."),
            ("hellenhild", "frost-giant", "Baron Hellenhild", "hellenhild", "Barão dos gigantes do gelo, neutro e mau."),
            ("braxow", "stone-giant", "Baron Braxow", "braxow", "Barão dos gigantes de pedra, neutro.")):
        novo(slug, base, nome, token, texto=texto)
    novo("tug", "storm-giant", "Tug", "storm-giant", texto="Guarda da corte (conferir p.212).")
    novo("cog", "storm-giant", "Cog", "storm-giant", texto="Guarda da corte (conferir p.212).")
    a = novo("hekaton", "storm-giant", "King Hekaton", "king-hekaton",
             texto="Rei dos gigantes da tempestade, preso no Morkoth. Acorda confuso e hostil.")
    pv(a, 330)
    remover(a, "Rock")
    golpe(a, "Greatsword", "Corrente quebrada (alcance 4,5 m)", 3, 6, "bludgeoning", 14)
    traco(a, "hekaton", "Balista arrancada", "Sem pedras: pode pegar uma balista do navio e usá-la (p.222).")

    novo("pow-ming", "mage", "Pow Ming", "pow-ming", texto="Banqueira e chefe de segurança da Grande Dama.")
    a = novo("drylund", "noble", "Lord Khaspere Drylund", "khaspere-drylund",
             texto="Dono da Grande Dama e agente do Kraken. Slarkrethel pode matá-lo por telepatia (20 de psíquico).")
    ca(a, 11)
    novo("nelvin", "bandit-captain", "Captain Nelvin Storn", "bandit-captain", lado=-1,
         texto="Capitão da Grande Dama.")
    novo("marinheiro", "bandit", "Marinheiro da Grande Dama", "bandit", "Humanoides", -1, False)
    novo("tholtz", "archmage", "Captain Tholtz Daggerdark", "tholtz-daggerdark", lado=-1,
         texto="Arquimago capitão do Morkoth, escravo devoto de Slarkrethel.")
    novo("rool", "assassin", "Rool", "assassin", lado=-1, texto="Primeiro imediato do Morkoth. Odeia o capitão.")
    novo("kraken-cultist", "cultist", "Cultista da Sociedade Kraken", "cultist", "Humanoides", -1, False)
    novo("slarkrethel", "kraken", "Slarkrethel", "kraken", "Bestas e monstros", -1,
         texto="O kraken. Se o grupo ficar mais de 1 hora no Morkoth, ele chega.")
    novo("laeral", "archmage", "Laeral Silverhand", "archmage", texto="Lady Mage de Waterdeep.")

    a = novo("hulking-crab", "giant-crab", "Hulking Crab", "hulking-crab", "Bestas e monstros", -1, False)
    ca(a, 17), pv(a, 76, formula="8d12 + 24"), nd(a, 5), atributos(a, str=19, dex=8, con=16)
    a["system"]["traits"]["size"] = "huge"
    a["prototypeToken"].update(width=3, height=3)
    dano(achar(a, "Claw"), 2, 8, "bludgeoning")
    traco(a, "hulking-crab", "Ataques Múltiplos", "Dois ataques com as garras.")
    novo("giant-crab", "giant-crab", "Giant Crab", "crab", "Bestas e monstros", -1, False)
    novo("killer-whale", "killer-whale", "Killer Whale", "killer-whale", "Bestas e monstros", 0, False)
    novo("hunter-shark", "hunter-shark", "Hunter Shark", "giant-shark", "Bestas e monstros", -1, False)
    novo("steam-mephit", "steam-mephit", "Steam Mephit", "steam-mephit", "Elementais e construtos", -1, False)
    novo("merrow", "merrow", "Merrow", "merrow", "Bestas e monstros", -1, False)
    return saida


def covil_do_dragao():
    saida = {}

    def novo(slug, base, nome, token, categoria, unico=False):
        saida[slug] = criar(slug, base, nome, token, 6, categoria, unico, -1)
        return saida[slug]

    novo("gargula", "gargoyle", "Gárgula", "gargoyle", "Elementais e construtos")
    novo("elemental-ar-covil", "air-elemental", "Elemental do ar do tesouro", "air-elemental",
         "Elementais e construtos")
    a = novo("shaxan", "mummy-lord", "Shaxan Kazraat (senhor das múmias)", "mummy", "Mortos-vivos", True)
    bio(a, "<p>Senhor das múmias dos seis sarcófagos do tesouro.</p>")
    a = novo("wormling", "purple-worm", "Filhote de verme púrpura", "purple-worm", "Bestas e monstros")
    remover(a, "Multiattack", "Tail Stinger", "Tunneler")
    ca(a, 12), pv(a, 42, formula="5d10 + 15"), nd(a, 2), atributos(a, str=16, dex=7, con=16, wis=6, cha=2)
    a["system"]["traits"]["size"] = "lg"
    a["prototypeToken"].update(width=2, height=2)
    a["system"]["attributes"]["movement"]["walk"] = 20
    dano(achar(a, "Bite"), 1, 8, "piercing")
    traco(a, "wormling", "Versão filhote", "Mordida simples, sem engolir (conferir p.244).")
    return saida


# slug: (token da arte gerada, retrato ou None)
ARTE = {
    "ayla-n8": ("z-04-ayla-zeif-token", "z-03-ayla-zeif-retrato"),
    "ayla-n10": ("z-04-ayla-zeif-token", "z-03-ayla-zeif-retrato"),
    "ayla-n12": ("z-04-ayla-zeif-token", "z-03-ayla-zeif-retrato"),
    "calamed": ("z-06-calamed-token", "z-05-calamed-retrato"),
    "ulmay": ("z-08-ulmay-token", None),
    "erlin": ("z-10-erlin-token", "z-09-erlin-retrato"),
    "corpse-mound": ("z-11-monte-de-cadaveres-token", None),
    "dust-thirster": ("z-12-sedento-do-po-token", None),
    "oozasis": ("z-13-oozasis-token", None),
    "desert-mummy": ("z-14-mumia-gigante-token", None),
    "uthor": ("x-04-uthor-token", "x-03-uthor-retrato"),
    "gryhawk": ("x-11-gryhawk-token", None),
    "kraken-cultist": ("x-09-agente-do-kraken-token", None),
}


def vestir(slug: str, ator: dict) -> None:
    if slug not in ARTE:
        return
    token, retrato = ARTE[slug]
    ator["prototypeToken"]["texture"]["src"] = imagem(token)
    ator["img"] = f"{ASSETS}/art/npcs/{retrato}.webp" if retrato else imagem(token)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    todos = {}
    for fazer in (deserto, versoes, covis, mar, covil_do_dragao):
        parte = fazer()
        repetidos = set(parte) & set(todos)
        if repetidos:
            raise ValueError(f"slug repetido: {repetidos}")
        todos |= parte
    faltando = []
    for slug, ator in todos.items():
        vestir(slug, ator)
        caminho = COMUM / "atores" / f"{slug}.json"
        if caminho.is_file():
            anterior = json.loads(caminho.read_text(encoding="utf-8"))
            if anterior["folder"] != ator["folder"]:
                faltando.append(slug)
                continue
        token = ator["prototypeToken"]["texture"]["src"][len(f"modules/{MOD}/"):]
        if not (COMUM.parent.parent / "modulo" / MOD / token).is_file():
            print(f"{slug}: token ausente {token}")
        caminho.write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(todos) - len(faltando)} atores gravados; já existiam em outro ato: {faltando}")


if __name__ == "__main__":
    main()
