"""PdMs nomeados que faltavam (documento 01, seção 10): ficha do SRD indicada, nome, token e uma linha.

Também a criatura do apêndice C que faltava (esqueleto de thunderbeast) e criaturas do SRD citadas na seção 11.2.

Uso:
    python scripts/atores_pdms.py
"""
import json
import sys

from atores import COMUM, bio, pv
from atores_ato456 import criar, gigante_deserto, imagem
from documentos import MOD

HOMEM, MULHER = "z-01-gigante-deserto-guerreiro-token", "z-02-gigante-deserto-guerreira-token"

# slug: (base no SRD, nome, token, ato, categoria, único, disposição, linha de apresentação)
PDMS = {
    # Ato 3
    "nirva": ("cloud-giant", "Nirva", "cloud-giant", 3, "PdMs", True, 0, "Gigante das nuvens em Secomber, irmã de Jaral."),
    "jaral": ("cloud-giant", "Jaral", "cloud-giant", 3, "PdMs", True, 0, "Gigante das nuvens em Secomber, irmão de Nirva."),
    "silixia": ("young-brass-dragon", "Silixia", "brass-dragon", 3, "PdMs", True, 0,
                "Dragoa de latão jovem do Gray Vale. Fala muito e troca informação por boa conversa."),
    "zorkh": ("stone-giant", "Zorkh", "stone-giant", 3, "PdMs", True, 0, "Gigante de pedra mudo de Orlbar."),
    "stolvor": ("fire-giant", "Stolvor", "fire-giant", 3, "PdMs", True, -1,
                "Gigante do fogo com um bastão do Vonindod."),
    "zaastrid": ("fire-giant", "Zaastrid", "fire-giant", 3, "PdMs", True, -1,
                 "Gigante do fogo com um bastão do Vonindod."),
    "kaltivar": ("frost-giant", "Kaltivar", "frost-giant", 3, "PdMs", True, -1,
                 "Gigante do gelo no cerco de Xantharl's Keep."),
    "worvil": ("bandit-captain", "Worvil Forkbeard", "bandit-captain", 3, "PdMs", True, 0,
               "O anão procurado do cartaz H-11."),
    "tylandar": ("noble", "Tylandar", "noble", 3, "PdMs", True, 0, "Nobre aniversariante de Amphail."),
    "oboth": ("veteran", "Oboth", "veteran", 3, "PdMs", True, 0, "Líder mercenário em Mornbryn's Shield."),
    "orok": ("commoner", "Orok", "commoner", 3, "PdMs", True, 1, "Menino fugido da tribo Urso Azul."),
    "hruk": ("hill-giant", "Hruk", "hill-giant", 3, "PdMs", True, 0,
             "Marido de Moog, agora a serviço de Guh. Quer voltar para a esposa."),
    "mulara": ("cloud-giant", "Mulara", "cloud-giant", 3, "PdMs", True, 0, "Gigante das nuvens prudente em Waterdeep."),
    "nimbolo": ("cloud-giant", "Count Nimbolo", "cloud-giant", 3, "PdMs", True, 0,
                "Gigante das nuvens prudente em Waterdeep, par de Mulara."),
    "vadul": ("mage", "Vadul Sasson", "mage", 3, "PdMs", True, 0,
                    "Estudioso em Luskan que recuperou o corpo de um gigante do deserto."),
    # Ato 4
    "zaltember": ("fire-giant", "Zaltember", "zaltember", 4, "PdMs", True, 0, "Filho da família de Zalto."),
    "zali": (None, "Zali", MULHER, 4, "PdMs", True, -1, "Vigia da entrada da pirâmide, meio enterrada na areia."),
    "barabay": (None, "Barabay", HOMEM, 4, "PdMs", True, -1, "Limpa crânios na área 2."),
    "harume": (None, "Harume", HOMEM, 4, "PdMs", True, -1, "Companheiro de Barabay, saiu para caçar na versão de 4."),
    "multama": (None, "Multama", MULHER, 4, "PdMs", True, 0, "Reza no templo de Grumbar, com o falchion no fogo."),
    "hadra": (None, "Hadra", MULHER, 4, "PdMs", True, -1, "Dorme na sala de areia."),
    "vikal": (None, "Vikal", HOMEM, 4, "PdMs", True, -1, "Patrulha a tumba 14B."),
    "dalla": (None, "Dalla", MULHER, 4, "PdMs", True, -1, "Patrulha a tumba 14C e rende Zali."),
    "mira-burma": (None, "Mira Burma", "z-07-mira-burma-token", 4, "PdMs", True, 0,
                   "Ama Calamed e quer a tribo de volta aos velhos modos."),
    "yalaya": (None, "Yalaya", MULHER, 4, "PdMs", True, -1, "Batedora vista em Ascore com a cabeça de um gigante."),
    "rabira": (None, "Rabira", MULHER, 4, "PdMs", True, -1, "Batedora que acompanha Yalaya em Ascore."),
    "kayga": (None, "Kayga", MULHER, 4, "PdMs", True, -1, "Segue o castelo de Count Nimbolo por terra."),
    "isa": (None, "Isa", MULHER, 4, "PdMs", True, -1, "Segue o castelo de Count Nimbolo com Kayga."),
    "dariq": (None, "Dariq", HOMEM, 4, "PdMs", True, -1, "Terceiro dos caçadores que seguem Count Nimbolo."),
    # Ato 5
    "vaasha": ("storm-giant", "Vaasha", "vaasha", 5, "PdMs", True, 0, "Caçadora franca da corte de Turbilhão."),
    "nimir": ("storm-giant", "Nimir", "nimir", 5, "PdMs", True, 1,
              "Guarda leal que acredita na aliança com os pequenos."),
    "orlekto": ("storm-giant", "Orlekto", "orlekto", 5, "PdMs", True, -1,
                "Apaixonado por Mirran, é o traidor dentro da guarda."),
    "klarz": ("bandit-captain", "Captain Klarz", "bandit-captain", 5, "PdMs", True, 0, "Capitão de uma rota de busca."),
    "drashk": ("bandit-captain", "Captain Drashk", "bandit-captain", 5, "PdMs", True, 0, "Capitão de uma rota de busca."),
    "sharlasta": ("bandit-captain", "Sharlasta Stormsword", "bandit-captain", 5, "PdMs", True, 0,
                  "Capitã de uma rota de busca."),
    "skum-lord": ("merrow", "Skum Lord", "x-01-skum-lord-token", 5, "PdMs", True, -1,
                  "Chefe de uma célula da Sociedade Kraken."),
    "lider-reefkin": ("bandit-captain", "Líder Reefkin", "x-02-lider-reefkin-token", 5, "PdMs", True, -1,
                      "Chefe de outra célula da Sociedade Kraken."),
    "ghald": ("mage", "Ghald", "x-06-ghald-token", 5, "PdMs", True, -1, "Agente do Kraken."),
    "unferth": ("assassin", "Unferth", "x-07-unferth-token", 5, "PdMs", True, -1, "Agente do Kraken."),
    "cavaleiro-lua-azul": ("knight", "Cavaleiro da Lua Azul", "x-08-cavaleiro-lua-azul-token", 5, "PdMs", False, 1,
                           "Ordem que caça a Sociedade Kraken."),
    "agente-do-kraken": ("spy", "Agente do Kraken", "x-09-agente-do-kraken-token", 5, "Humanoides", False, -1,
                         "Olhos e ouvidos da Sociedade nas cidades."),
    "bruxo-merrow": ("merrow", "Bruxo merrow de Ascarle", "x-10-bruxo-merrow-token", 5, "PdMs", True, -1,
                     "Guarda os segredos do Kraken em Ascarle."),
    # criaturas citadas na seção 11 que ainda não existiam
    "thunderbeast": ("triceratops", "Thunderbeast Skeleton", "thunderbeast-skeleton", 3, "Mortos-vivos", False, -1,
                     "Esqueleto animado de Morgur's Mound. CA 13 e vulnerável a concussão."),
    "swarm-of-bats": ("swarm-of-bats", "Swarm of Bats", "raven", 1, "Bestas e monstros", False, -1, ""),
    "giant-frog": ("giant-frog", "Giant Frog", "rat", 1, "Bestas e monstros", False, -1, ""),
    "giant-centipede": ("giant-centipede", "Giant Centipede", "spiders", 1, "Bestas e monstros", False, -1, ""),
    "grick": ("grick", "Grick", "roper", 1, "Bestas e monstros", False, -1, ""),
    "thug": ("thug", "Thug", "thug", 1, "Humanoides", False, -1, ""),
    "sahuagin": ("sahuagin", "Sahuagin", "merrow", 5, "Humanoides", False, -1, ""),
    "giant-shark": ("giant-shark", "Giant Shark", "giant-shark", 5, "Bestas e monstros", False, -1, ""),
    "giant-octopus": ("giant-octopus", "Giant Octopus", "octopus", 5, "Bestas e monstros", False, -1, ""),
    "assassin": ("assassin", "Assassin", "assassin", 5, "Humanoides", False, -1, ""),
    "spy": ("spy", "Spy", "spy", 5, "Humanoides", False, -1, ""),
    "mage": ("mage", "Mage", "mage", 5, "Humanoides", False, -1, ""),
    "shield-guardian": ("shield-guardian", "Shield Guardian", "shield-guardian", 5, "Elementais e construtos",
                        False, -1, ""),
    "centaur": ("centaur", "Centauro amaldiçoado", "centaur", 3, "Bestas e monstros", False, -1, ""),
    "dryad": ("dryad", "Dríade", "dryad", 3, "Bestas e monstros", False, 0, ""),
    "couatl": ("couatl", "Couatl", "coautl", 3, "Elementais e construtos", False, 0, ""),
    "griffon-selvagem": ("griffon", "Grifo faminto", "griffin", 3, "Bestas e monstros", False, -1, ""),
    "helmed-horror": ("animated-armor", "Horror de elmo", "helmed-horror", 4, "Elementais e construtos", False, -1,
                      "Substituto do documento 01: armadura animada com 60 PV, voa e é imune a magic missile."),
    "goat": ("goat", "Goat", "yak", 4, "Bestas e monstros", False, 0, ""),
}


def todos() -> dict:
    saida = {}
    for slug, (base, nome, token, ato, categoria, unico, lado, texto) in PDMS.items():
        if base is None:
            ator = gigante_deserto(slug, nome, ato, categoria, unico, texto, lado)
            ator["img"] = imagem(token)
            ator["prototypeToken"]["texture"]["src"] = imagem(token)
            ator["prototypeToken"]["disposition"] = lado
        else:
            ator = criar(slug, base, nome, token, ato, categoria, unico, lado)
            ator["prototypeToken"]["disposition"] = lado
            if texto:
                bio(ator, f"<p>{texto}</p>")
        if slug == "thunderbeast":
            ator["system"]["attributes"]["ac"].update(flat=13, calc="flat")
            ator["system"]["traits"]["dv"] = {"value": ["bludgeoning"], "bypasses": [], "custom": ""}
            ator["system"]["details"]["type"]["value"] = "undead"
        if slug == "helmed-horror":
            pv(ator, 60, formula="")
            ator["system"]["attributes"]["movement"]["fly"] = 30
        saida[slug] = ator
    return saida


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    achados = todos()
    sem_token = []
    for slug, ator in achados.items():
        ator["flags"].setdefault(MOD, {})["code"] = slug
        caminho_token = ator["prototypeToken"]["texture"]["src"][len(f"modules/{MOD}/"):]
        if not (COMUM.parent.parent / "modulo" / MOD / caminho_token).is_file():
            sem_token.append((slug, caminho_token))
        (COMUM / "atores" / f"{slug}.json").write_text(json.dumps(ator, ensure_ascii=False, indent=2) + "\n",
                                                       encoding="utf-8")
    print(f"{len(achados)} atores gravados; sem token: {sem_token}")


if __name__ == "__main__":
    main()
