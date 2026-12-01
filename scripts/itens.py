"""Itens do apêndice B do livro e do suplemento do deserto (documento 01, seções 12.1 e 12.2).

Descrições com palavras próprias. Cada item parte de um item parecido do SRD, sem as atividades dele:
os efeitos são resolvidos pela descrição. Saída: fonte/_comum/itens-atos/<slug>.json.

Uso:
    python scripts/itens.py
"""
import json
import sys
from pathlib import Path

import atores
from atores import item_srd

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "fonte" / "_comum" / "itens-atos"
ARTE = "modules/skt-remix-ptbr/assets/art/itens"

# slug: (nome, base no SRD, raridade, sintonização, atos que levam o item, descrição em parágrafos)
ITENS = {
    "bandeira-krig": ("Bandeira da Runa Krig", ("items/trinket", "pearl-of-power"), "rare", True, ["ato4"], [
        "Estandarte de pano vermelho com a runa krig (guerra), de 1,5 x 1 m.",
        "<strong>Coragem</strong> (ação bônus, 10 min): você e aliados a 6 m não ficam amedrontados.",
        "<strong>Sentinela:</strong> você vê criaturas invisíveis a até 6 m da bandeira, na linha de visão.",
        "<strong>Escudo</strong> (ação bônus, 1 min): ataques à distância contra você e aliados a 6 m têm desvantagem.",
        "Coragem e Escudo recarregam num descanso curto ou longo.",
        "<strong>Dádiva:</strong> em 8 horas, grave a runa no chão e a bandeira se desfaz numa esfera fixa de 150 m "
        "de raio: as criaturas escolhidas ficam imunes a medo e ganham +1 na CA e nos ataques."]),
    "pedra-de-sangue": ("Pedra de Sangue", ("items/trinket", "pearl-of-power"), "rare", True, ["ato2", "ato4"], [
        "Diamante de ao menos 5.000 po com a runa blod e o sangue de uma criatura no coração.",
        "Como ação, você sente a distância e a direção do parente de sangue (ou do próprio dono do sangue) vivo "
        "mais próximo. Se a pedra quebrar, o sangue evapora."]),
    "garra-wyrm": ("Garra da Runa Wyrm", ("items/trinket", "pearl-of-power"), "rare", True, ["ato6"], [
        "Garra de dragão banhada em prata com a runa wyrm.",
        "<strong>Matadora</strong> (ação, 3 usos por amanhecer): um dragão a até 9 m faz resistência de "
        "Constituição ou fica vulnerável a todo dano até o fim do próximo turno dele.",
        "<strong>Escudo:</strong> resistência ao dano de sopros de dragão.",
        "<strong>Dádiva:</strong> em 8 horas, a garra vira uma esfera fixa de 30 m de raio onde dragões têm "
        "desvantagem em resistências e voam no máximo 3 m."]),
    "concha-teletransporte": ("Concha de Teletransporte", ("items/trinket", "pearl-of-power"), "rare", True,
                              ["ato4", "ato5"], [
        "Concha enorme (75 cm, 9 kg) com a runa uvar. Cada lorde gigante tem uma.",
        "Como ação, ao soprar, leva quem estiver sintonizado e o grupo ao destino fixo gravado nela, sem erro. "
        "Neste módulo, o destino é Turbilhão. Só funciona de novo depois do amanhecer."]),
    "cetro-korolnor": ("Cetro de Korolnor", ("items/weapon", "club"), "artifact", True, ["ato5"], [
        "Um dos dez Cetros Regentes de Shanatar: mitral, com disco de sete gemas azuis. Clava mágica +3.",
        "10 cargas, recupera 1d6+4 ao amanhecer. Permite usar o Trono do Crânio de Dragão.",
        "1 carga: saber a distância até a superfície, no subsolo ou sob a água. 2 cargas: enviar mensagem. "
        "3 cargas: teletransporte, sem erro se o destino estiver a 18 m do trono."]),
    "lingote-skold": ("Lingote da Runa Skold", ("items/trinket", "pearl-of-power"), "veryRare", True, ["ato4"], [
        "Lingote de ferro de 1 m com a runa skold (escudo) em prata.",
        "+1 na CA. <strong>Vínculo</strong> (ação bônus, descanso curto ou longo): até o fim do seu próximo turno, "
        "todo dano em uma criatura a 9 m vira 1, e você sofre metade do que foi evitado, sem redução.",
        "<strong>Dádiva:</strong> em 8 horas, passa a magia para um escudo (+1 na CA e, uma vez por descanso longo, "
        "ficar com 1 PV em vez de cair) ou uma arma de duas mãos (mágica, +1 na CA)."]),
    "malhete-venn": ("Malhete da Runa Venn", ("items/trinket", "pearl-of-power"), "rare", True, ["ato4"], [
        "Martelo de madeira com a runa venn (amigo) em mitral, usado por gigantes para encerrar disputas.",
        "No começo de cada combate, antes do seu primeiro turno, ataques contra você têm desvantagem.",
        "<strong>Vínculo de amizade</strong> (ação, descanso longo): no minuto seguinte, a primeira criatura a até "
        "18 m do ponto golpeado que ferir outra sofre dano psíquico igual a metade do que causou.",
        "<strong>Dádiva:</strong> vira uma esfera fixa de 9 m de raio onde mentir causa 5 de dano psíquico."]),
    "machado-de-gurt": ("Machado de Gurt", ("items/weapon", "greataxe"), "legendary", True, ["ato3"], [
        "Machado grande de gigante (147 kg), carregado por Harshnag. +1 em ataque e dano.",
        "Causa 3d12 cortante, mais 2d12 contra humanos. Abaixo de -18 °C, brilha como tocha.",
        "Como ação, uma vez por amanhecer, aquece metal ao contrário: dano de frio, CD 13.",
        "Os bárbaros Uthgardt reconhecem a arma e atacam o gigante que a empunhar."]),
    "orbe-de-navegacao": ("Orbe de Navegação", ("items/trinket", "pearl-of-power"), "veryRare", True,
                          ["ato2", "ato4"], [
        "Esfera oca de mitral de 2,1 m com a runa skye, presa a um castelo das nuvens.",
        "Quem a toca sabe a altitude do castelo. Como ação, tocando: subir ou descer, mover a 1,6 km/h em linha "
        "reta, parar, ou girar 90 graus. Sem a orbe, o castelo fica parado onde está."]),
    "opala-ild": ("Opala da Runa Ild", ("items/trinket", "pearl-of-power"), "rare", True, ["ato3", "ato4"], [
        "Opala de fogo triangular com a runa ild, morna ao toque. (conferir a raridade no livro)",
        "Resistência a dano de frio. Como ação: acender um objeto inflamável a até 3 m, ou apagar chamas abertas "
        "nesse raio.",
        "<strong>Dádiva:</strong> em 8 horas, passa para uma arma (+1d6 de fogo) ou armadura (resistência a frio)."]),
    "orbe-stein": ("Orbe da Runa Stein", ("items/trinket", "pearl-of-power"), "rare", True, ["ato4"], [
        "Esfera de granito do tamanho de um punho, com veios que formam a runa stein.",
        "Você não pode ser petrificado. <strong>Posição indômita</strong> (ação, 1 min): vantagem contra ser "
        "movido; inimigos que chegam a 3 m fazem Força CD 12 ou param ali.",
        "<strong>Passo terreno</strong> (ação bônus, descanso curto ou longo): mesclar se às rochas.",
        "<strong>Dádiva:</strong> passa para um escudo (resistência a armas à distância) ou botas (vantagem em "
        "resistências de Força e reação para não cair)."]),
    "flamula-vind": ("Flâmula da Runa Vind", ("items/trinket", "pearl-of-power"), "veryRare", True, ["ato4"], [
        "Flâmula de seda azul com a runa vind. Tremula no mastro do Krigvind (livro p. 168 do PDF). (conferir a raridade no livro)",
        "Você não sufoca. Ação: voar até 6 m. Reação, uma vez por descanso: não sofrer dano de queda. Levitar como "
        "ação bônus, uma vez por descanso.",
        "<strong>Dádiva:</strong> passa para armadura (+1,5 m de deslocamento, sem desvantagem em Furtividade) ou "
        "para botas ou manto (até 6 m do deslocamento em voo e queda suave)."]),
    "pocao-tamanho-gigante": ("Poção do Tamanho de Gigante", ("items/potion", "potion-of-growth"), "legendary", False,
                              ["ato3", "ato4", "ato5", "ato6"], [
        "Por 24 horas, quem for Médio ou menor fica Enorme, com Força 25 e o dobro de PV máximos e atuais.",
        "Alcance corpo a corpo +1,5 m e três vezes os dados de dano das armas. Ao acabar, PV acima do máximo viram "
        "PV temporários."]),
    "robe-das-serpentes": ("Robe das Serpentes", ("items/trinket", "pearl-of-power"), "uncommon", True, ["ato5"], [
        "Manto de seda com 1d4+3 serpentes bordadas, usado por Pow Ming.",
        "Como ação bônus, uma serpente salta do robe e vira uma cobra venenosa gigante que luta por você por "
        "1 hora. Ela não volta; sem serpentes, o robe é comum."]),
    "bastao-do-vonindod": ("Bastão do Vonindod", ("items/trinket", "pearl-of-power"), "rare", True,
                           ["ato2", "ato3", "ato4"], [
        "Bastão de adamantina de 1,2 m (45 kg), feito para a mão de um gigante do fogo.",
        "10 cargas, recupera 1d6+4 ao amanhecer. 1 carga: localizar objeto. Para peças de adamantina, como os "
        "fragmentos do Vonindod, o alcance cresce 16 km."]),
    "fragmento-ise": ("Fragmento da Runa Ise", ("items/trinket", "pearl-of-power"), "veryRare", True, ["ato3"], [
        "Lâmina de gelo do tamanho de uma adaga com a runa ise acesa dentro.",
        "Resistência a fogo. Ações, cada uma uma vez por descanso: congelar uma esfera de 3 m de raio de água; "
        "manto de gelo que anula o próximo golpe físico em 1 minuto; tempestade de gelo (CD 17).",
        "<strong>Dádiva:</strong> passa para um manto (resistência a fogo e vantagem em Furtividade na neve) ou "
        "botas (ignorar terreno difícil e andar sobre a água)."]),
    "trono-cranio-de-dragao": ("Trono do Crânio de Dragão", ("items/trinket", "pearl-of-power"), "artifact", False,
                               ["ato5"], [
        "Trono de obsidiana flutuante sobre quatro crânios de dragões azuis anciões. Fica na sala do trono.",
        "Quem se sentar sem um Cetro Regente fica paralisado num campo de força.",
        "Com o cetro: voa 9 m e atravessa pedra. 9 cargas ao amanhecer. 1: relâmpago (CD 19, 14d6). 2: globo de "
        "invulnerabilidade. 3: dragão azul espectral por 1 minuto, com uma mordida e duas garras no fim do seu turno.",
        "Só se destrói quebrando cinco Cetros Regentes sobre ele ao mesmo tempo."]),
    "diamante-stig": ("Diamante da Runa Stig", ("items/trinket", "pearl-of-power"), "rare", True, ["ato4"], [
        "Esfera de diamante com a runa stig (luz) ardendo dentro. Está no altar do templo de Grumbar.",
        "Resistência a dano radiante. Ação, uma vez por descanso: farol da esperança.",
        "<strong>Explosão cegante</strong> (ação, descanso): raio de 9 m, Constituição CD 17 ou cego por 1 minuto, "
        "repetindo no fim de cada turno.",
        "Ação: luz plena em 18 m e penumbra por mais 18 m, ou apenas 1,5 m de cada.",
        "<strong>Dádiva:</strong> em 8 horas, a runa passa para uma arma ou tocha, e o diamante se desfaz."]),
    "flame-tongue-de-ayla": ("Língua de Fogo de Ayla", ("items/weapon", "flame-tongue-longsword"), "rare", True,
                             ["ato4"], [
        "Falchion de Ayla Zeif. Acesa, causa 2d6 de fogo extra e ilumina.",
        "Encolhe até o tamanho de quem se sintonizar."]),
    "calice-de-ouro": ("Cálice de ouro de Ulmay", ("items/trinket", "pearl-of-power"), "", False, ["ato4"], [
        "Cálice enorme em que Ulmay bebe. Vale 500 po e pesa 45 kg."]),
}


def construir() -> dict:
    saida = {}
    for slug, (nome, (subpasta, base), raridade, sintoniza, _atos, paragrafos) in ITENS.items():
        item = item_srd(subpasta, base, f"apendice|{slug}", nome)
        sistema = item["system"]
        sistema["description"] = {"value": "".join(f"<p>{p}</p>" for p in paragrafos), "chat": ""}
        if raridade or "rarity" in sistema:
            sistema["rarity"] = raridade
        sistema["attunement"] = "required" if sintoniza else ""
        sistema.pop("price", None)
        sistema["source"] = {"book": "Livro, apêndice B" if slug not in ("diamante-stig", "flame-tongue-de-ayla",
                                                                       "calice-de-ouro") else "Suplemento"}
        if item["type"] != "weapon":
            sistema["activities"] = {}
            sistema["uses"] = {"max": "", "spent": 0, "recovery": []}
        item["effects"] = []
        saida[slug] = item
    # ajustes das armas
    machado = saida["machado-de-gurt"]["system"]
    machado["damage"]["base"].update(number=3, denomination=12)
    machado["magicalBonus"] = 1
    saida["cetro-korolnor"]["system"]["magicalBonus"] = 3
    saida["diamante-stig"]["img"] = f"{ARTE}/it-01-diamante-stig.webp"
    return saida


def atos_do_item() -> dict[str, list[str]]:
    return {slug: dados[4] for slug, dados in ITENS.items()}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)
    achados = construir()
    for slug, item in achados.items():
        item["folder"] = atores.doc_id("folder", "item|apendice")
        (SAIDA / f"{slug}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(achados)} itens dos atos")


if __name__ == "__main__":
    main()
