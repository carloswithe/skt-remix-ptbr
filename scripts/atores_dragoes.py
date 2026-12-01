"""Atores e itens dos seis arcos de dragão (documento 01, seção 7).

Grava fonte/_comum/atores/<slug>.json e fonte/_comum/itens-dragoes/<slug>.json.
Criaturas sem token no módulo mantêm a imagem do SRD do sistema.

Uso:
    python scripts/atores_dragoes.py
"""
import copy
import json
import sys

import yaml

from atores import COMUM, achar, atributos, bio, ca, item_srd, pv, remover, traco
from documentos import ASSETS, MOD, stats
from ids import doc_id
from srd import MONSTROS, monstro

ITENS = COMUM / "itens-dragoes"
RETIRADA = ("Um ancião vai embora ao perder um quarto dos pontos de vida, no fim da terceira rodada ou quando "
            "conseguir o que queria, o que vier primeiro. Anuncie a presença antes de qualquer sopro.")


def pasta(categoria: str) -> str:
    return doc_id("folder", f"ator|ato7|{categoria}")


def criar(slug, base, nome, token=None, categoria="PdMs", unico=True, lado=-1, retrato=None, texto=None):
    ator = monstro(base, slug, f"{ASSETS}/tokens/{token}.webp" if token else "", nome, pasta(categoria), unico)
    if not token:
        original = yaml.safe_load(next(MONSTROS.rglob(f"{base}.yml")).read_text(encoding="utf-8"))
        ator["img"] = original.get("img") or "icons/svg/mystery-man.svg"
        ator["prototypeToken"]["texture"]["src"] = original["prototypeToken"]["texture"].get("src") or ator["img"]
    if retrato:
        ator["img"] = f"{ASSETS}/art/npcs/{retrato}.webp"
    ator["prototypeToken"]["disposition"] = lado
    if texto:
        bio(ator, f"<p>{texto}</p>")
    ator["flags"].setdefault(MOD, {})["code"] = slug
    return ator


def pericia(ator, chave, total=None):
    """Marca proficiência; 'total' anota o bônus pedido pelo documento."""
    ator["system"].setdefault("skills", {}).setdefault(chave, {})["value"] = 1


def anciao(slug, base, nome, token, retrato, texto):
    a = criar(slug, base, nome, token, "Dragões", True, 0, retrato, texto)
    traco(a, slug, "Retirada", RETIRADA)
    return a


def todos() -> dict:
    s = {}

    def novo(slug, *args, **kw):
        s[slug] = criar(slug, *args, **kw)
        return s[slug]

    a = novo("ysolde", "mage", "Ysolde Varkas", "y-2-ysolde-varkas-token", retrato="y-1-ysolde-varkas-retrato",
             texto="Tiefling alta, mantos púrpura, véu de escamas de prata e luvas que nunca tira. Fala com calma e "
                   "chama todos pelo nome completo. Quer três anciões para o Culto; teme ser descartada por um dragão.")
    remover(a, "Fireball", "Cone of Cold", "Greater Invisibility")
    for magia in ("sanctuary", "command", "spirit-guardians"):
        item = item_srd("spells", magia, "ysolde")
        item["system"]["preparation"] = {"mode": "prepared", "prepared": True}
        a["items"].append(item)

    # A1
    s["claugiyliamatar"] = anciao("claugiyliamatar", "ancient-green-dragon", "Claugiyliamatar",
                                  "a1-2-claugiyliamatar-token", "a1-1-claugiyliamatar-retrato",
                                  "A Velha Morde-Ossos. Mastiga enquanto fala, chama o grupo de ossinhos e adora fofoca.")
    traco(s["claugiyliamatar"], "claugiyliamatar", "Magias e bolas de cristal",
          "Conjura como druida de nível 8, tem magias inatas e coleciona bolas de cristal (livro p.98, conferir).")
    novo("hesper", "druid", "Hesper Ramagris", "a1-6-hesper-ramagris-token", lado=1,
         retrato="a1-5-hesper-ramagris-retrato", texto="Druida que resiste no santuário com três árvores despertas.")
    novo("cultista-fanatico", "cult-fanatic", "Fanático do Culto", "cult-fanatic", "Humanoides", False)
    novo("zumbi", "zombie", "Zombie", None, "Mortos-vivos", False)
    novo("wight", "wight", "Wight", "wight", "Mortos-vivos", False)
    novo("veterano-culto", "veteran", "Veterano do Culto", "veteran", "Humanoides", False)

    # A2
    for slug, nome, texto in (("voaraghamanthar", "Voaraghamanthar", "O gêmeo conhecido, senhor do pântano."),
                              ("waervaerendor", "Waervaerendor", "O gêmeo oculto. Fica sob a água e completa frases.")):
        s[slug] = anciao(slug, "ancient-black-dragon", nome, "a2-2-voaraghamanthar-token",
                         "a2-1-gemeos-do-pantano-retrato", texto)
        traco(s[slug], slug, "Dois que são um", "Ligação mental com o gêmeo; as ações de covil são compartilhadas.")
    a = novo("odile", "veteran", "Capitã Odile Marrec", "a2-6-odile-marrec-token", lado=1,
             retrato="a2-5-odile-marrec-retrato", texto="Batedora da Lords' Alliance em Leilon, procura a patrulha perdida.")
    pericia(a, "prc"), pericia(a, "sur")
    novo("lizardfolk", "lizardfolk", "Lizardfolk", None, "Humanoides", False)
    novo("giant-crocodile", "giant-crocodile", "Giant Crocodile", None, "Bestas e monstros", False)
    novo("hydra", "hydra", "Hydra", None, "Bestas e monstros", False)
    novo("will-o-wisp", "will-o-wisp", "Will-o'-Wisp", None, "Mortos-vivos", False)

    # A3
    s["anaxaster"] = criar("anaxaster", "adult-blue-dragon", "Anaxaster", "a3-2-anaxaster-token", "Dragões", True, 0,
                           "a3-1-herdeiros-retrato", "Filho de Iymrith. Quer o covil e ser temido; teme parecer fraco. "
                                                     "Aceitou um presente de Ysolde.")
    s["chezzaran"] = criar("chezzaran", "adult-blue-dragon", "Chezzaran", "a3-3-chezzaran-token", "Dragões", True, 0,
                           "a3-1-herdeiros-retrato", "Filho de Iymrith. Quer sobreviver à mãe. Sabe que ela anda "
                                                     "disfarçada de gigante da tempestade.")
    novo("young-blue-dragon", "young-blue-dragon", "Cria favorita de Anaxaster", "blue-dragon", "Dragões", False)
    a = novo("tamsin", "scout", "Tamsin Vell", "a3-7-tamsin-vell-token", lado=1, retrato="a3-6-tamsin-vell-retrato",
             texto="Arqueóloga dos Harpers escondida entre os navios de pedra. Arcanismo e História +5.")
    pericia(a, "arc"), pericia(a, "his")

    # A4
    s["arveiaturace"] = anciao("arveiaturace", "ancient-white-dragon", "Arveiaturace", "a4-2-arveiaturace-token",
                               "a4-1-arveiaturace-retrato",
                               "A Viúva Branca. Carrega na sela o corpo do mago Meltharond e conversa com ele.")
    traco(s["arveiaturace"], "arveiaturace", "Agarrar e soltar",
          "Pode agarrar quem não se encolher e soltar de uma altura perigosa (livro p.95 e 108).")
    a = novo("korra", "berserker", "Korra Icetooth", "a4-6-korra-icetooth-token", lado=1,
             retrato="a4-5-korra-icetooth-retrato", texto="Guia caçadora cuja aldeia foi saqueada por gigantes.")
    pericia(a, "sur")

    # A5
    s["klauth"] = anciao("klauth", "ancient-red-dragon", "Klauth", "a5-2-klauth-token", "a5-1-klauth-retrato",
                         "O Velho Rosnado. Avô afável que elogia e faz pausas longas antes de ameaçar.")
    traco(s["klauth"], "klauth", "Varinha, anel e vidência",
          "Ataca e some. Usa uma varinha de relâmpago e um anel de resistência a frio, e vigia o Norte por vidência "
          "(livro p.97, conferir magias).")
    s["klauth"]["system"]["traits"].setdefault("dr", {"value": [], "bypasses": [], "custom": ""})
    s["klauth"]["system"]["traits"]["dr"]["value"] = ["cold"]
    novo("mago-culto", "mage", "Mago do Culto", "mage", "Humanoides", False)
    novo("half-red-veteran", "half-red-dragon-veteran", "Half-Red Dragon Veteran", "veteran", "Humanoides", False)

    # A6
    a = novo("eco", "adult-red-dragon", "Eco de Ashardalon", "a6-2-eco-token", "Dragões", True, -1,
             "a6-1-eco-de-ashardalon-retrato", "Duas vozes sobrepostas que discordam em detalhes. Quem decide é Ammet.")
    a["system"].setdefault("resources", {})["legact"] = {"value": 1, "max": 1}
    traco(a, "eco", "Coração de Ammet", "Recupera 20 PV no início de cada turno enquanto o coração bater.")
    traco(a, "eco", "Peito aberto", "Depois do sopro, o coração fica exposto até o fim do próximo turno: CA 19, 60 PV. "
                                    "Destruído, a regeneração cessa e o Eco perde mais 60 PV.")
    traco(a, "eco", "Semente", "Encostar a Semente de Dydd no coração exposto (ação, ataque corpo a corpo) o destrói "
                              "na hora e consome a semente.")
    traco(a, "eco", "Apenas 1 ação lendária", "Uma ação lendária por rodada. Abaixo do nível 12, use 200 PV.")
    a = novo("coracao-ammet", "commoner", "Coração de Ammet", None, "Elementais e construtos", True)
    remover(a, "Club")
    ca(a, 19), pv(a, 60)
    a["system"]["attributes"]["movement"]["walk"] = 0
    traco(a, "coracao-ammet", "Exposto", "Só pode ser atingido depois do sopro do Eco.")
    a = novo("dydd", "druid", "Dydd (espírito)", "a6-6-dydd-token", lado=1, retrato="a6-5-dydd-retrato",
             texto="O druida que perfurou o coração de Ashardalon.")
    traco(a, "dydd", "Ajuda de Dydd (1 vez)",
          "Todos os aliados ganham resistência a fogo até o fim da rodada e recuperam 4d8 PV.")
    novo("vrock", "vrock", "Vrock", None, "Bestas e monstros", False)
    novo("dretch", "dretch", "Dretch", None, "Bestas e monstros", False)
    return s


# slug: (nome, arte, raridade, sintonização, descrição)
ARTEFATOS = {
    "talisma-de-osso": ("Talismã de Osso", "a1-4-talisma-de-osso", "rare", True,
                        "Speak with animals e pass without trace, uma vez por amanhecer cada. Segredo: a dragoa sabe "
                        "onde o portador está."),
    "perola-do-pantano": ("Pérola do Pântano", "a2-4-perola-do-pantano", "rare", True,
                          "Respirar na água e enxergar até 18 m em água turva. Reação, uma vez por amanhecer: "
                          "resistência a dano ácido até o fim do próximo turno."),
    "escama-chave": ("Escama-Chave", "a3-5-escama-chave", "rare", False,
                     "Abre a passagem secreta do covil de Iymrith. Uma única vez, as gárgulas hesitam por 1 minuto."),
    "grimorio-de-meltharond": ("Grimório de Meltharond", "a4-4-grimorio-de-meltharond", "rare", False,
                               "Contém ice storm, cone of cold, wall of ice, protection from energy e teleportation circle."),
    "semente-de-dydd": ("Semente de Dydd", "a6-8-semente-de-dydd", "artifact", False,
                        "Consumível. Quando uma criatura a até 9 m morreria, ela fica com 1 PV; ou remove uma maldição. "
                        "Guardada, dá vantagem contra o sopro de Iymrith por 1 minuto no combate final."),
    "brasa-de-ammet": ("Brasa do Coração de Ammet", "a6-4-brasa-do-coracao", "veryRare", True,
                       "Amaldiçoada. +1 nos ataques e na CD de magias e resistência a fogo. Ao fim de cada descanso "
                       "longo, Carisma CD 15 ou o portador não recupera dados de vida. Só remove curse sobre a pessoa "
                       "quebra a sintonização."),
}


def itens() -> dict:
    saida = {}
    for slug, (nome, arte, raridade, sintoniza, texto) in ARTEFATOS.items():
        item = item_srd("items/trinket", "pearl-of-power", slug, nome)
        item["img"] = f"{ASSETS}/art/itens/{arte}.webp"
        item["system"]["description"] = {"value": f"<p>{texto}</p>", "chat": ""}
        item["system"]["rarity"] = raridade
        item["system"]["attunement"] = "required" if sintoniza else ""
        item["system"]["activities"] = {}
        item["system"]["uses"] = {"max": "", "spent": 0, "recovery": []}
        item["system"].pop("price", None)
        item["effects"] = []
        saida[slug] = item
    saida["varinha-de-relampagos"] = item_srd("items", "wand-of-lightning-bolts", "klauth")
    anel = item_srd("items/ring", "ring-of-cold-resistance", "klauth", "Anel de Resistência (frio)")
    anel["img"] = f"{ASSETS}/art/itens/a5-4-anel-do-vale.webp"
    saida["anel-do-vale"] = anel
    return saida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    atores = todos()
    for slug, ator in atores.items():
        (COMUM / "atores" / f"{slug}.json").write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n",
                                                       encoding="utf-8")
    ITENS.mkdir(parents=True, exist_ok=True)
    achados = itens()
    for slug, item in achados.items():
        item["folder"] = doc_id("folder", "item|ato7|Tesouro")
        (ITENS / f"{slug}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(atores)} atores e {len(achados)} itens dos arcos")


if __name__ == "__main__":
    main()
