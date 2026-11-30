"""Aventura temporária para conferir o formato dos documentos no Foundry.

Gera duas imagens rotuladas e fonte/skt-ato0/teste-formato.json. Depois do teste,
remover o JSON da fonte e recompilar tira a aventura do compêndio.

Uso:
    python scripts/teste_formato.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from documentos import ASSETS, Cena, aventura, journal, macro, pagina_texto, pasta, tabela
from srd import monstro

RAIZ = Path(__file__).resolve().parent.parent
PASTA_IMG = RAIZ / "modulo" / "skt-remix-ptbr" / "assets" / "maps" / "teste"
Q, COLS, LINHAS = 100, 20, 14

# trechos da parede divisória (y = 6), da esquerda para a direita
DIVISORIA = [("parede", 1, 2), ("porta", 2, 3), ("parede", 3, 4), ("porta_secreta", 4, 5), ("parede", 5, 6),
             ("porta_trancada", 6, 7), ("parede", 7, 8), ("janela", 8, 10), ("parede", 10, 11),
             ("terreno", 11, 13), ("parede", 13, 14), ("invisivel", 14, 16), ("parede", 16, 17),
             ("cortina", 17, 19)]
ROTULOS = {"porta": "PORTA", "porta_secreta": "SECRETA", "porta_trancada": "TRANCADA", "janela": "JANELA",
           "terreno": "TERRENO", "invisivel": "INVISIVEL", "cortina": "CORTINA"}
ESCADA = (16, 10, 2, 2)


def imagem(arquivo: str, cor, titulo: str, divisoria: bool) -> str:
    im = Image.new("RGB", (COLS * Q, LINHAS * Q), cor)
    d = ImageDraw.Draw(im)
    fonte, grande = ImageFont.load_default(size=26), ImageFont.load_default(size=70)
    for x in range(0, COLS * Q + 1, Q):
        d.line([(x, 0), (x, LINHAS * Q)], fill=(90, 90, 90), width=2)
    for y in range(0, LINHAS * Q + 1, Q):
        d.line([(0, y), (COLS * Q, y)], fill=(90, 90, 90), width=2)
    d.text((Q, Q // 2), titulo, font=grande, fill=(20, 20, 20))
    if divisoria:
        for tipo, a, b in DIVISORIA:
            d.line([(a * Q, 6 * Q), (b * Q, 6 * Q)], fill=(15, 15, 15) if tipo == "parede" else (180, 40, 40), width=14)
            if tipo in ROTULOS:
                d.text((a * Q + 4, 6 * Q + 14), ROTULOS[tipo], font=fonte, fill=(120, 0, 0))
    x, y, w, h = (v * Q for v in ESCADA)
    d.rectangle([x, y, x + w, y + h], outline=(100, 30, 150), width=8)
    d.text((x + 40, y + 85), "ESCADA", font=fonte, fill=(80, 0, 120))
    PASTA_IMG.mkdir(parents=True, exist_ok=True)
    im.save(PASTA_IMG / arquivo, "WEBP", quality=90)
    return f"{ASSETS}/maps/teste/{arquivo}"


def main() -> None:
    terreo = imagem("teste-terreo.webp", (205, 195, 175), "TESTE: TERREO", True)
    andar = imagem("teste-andar.webp", (170, 190, 210), "TESTE: ANDAR 1", False)

    pastas = {t: pasta(t, "SKT Teste", f"teste|{t}") for t in
              ("Actor", "Scene", "JournalEntry", "RollTable", "Macro")}
    goblin = monstro("goblin", "teste-goblin", f"{ASSETS}/tokens/goblin.webp", "Goblin de teste",
                     pastas["Actor"]["_id"])

    cena = Cena("TESTE-01", "SKT Teste: paredes, luzes e andares", COLS * Q, LINHAS * Q,
                escuridao=0.7, luz_global=False)
    cena.doc["folder"] = pastas["Scene"]["_id"]
    cena.nivel("terreo", "Térreo", terreo, 0, 10)
    cena.nivel("andar1", "Andar 1", andar, 10, 20)

    pagina = pagina_texto("TESTE|1", "Como conferir", "", 1)
    diario = journal("TESTE", "SKT Teste: como conferir", [pagina], pastas["JournalEntry"]["_id"])

    for tipo, a, b in DIVISORIA:
        cena.parede(tipo, (a, 6), (b, 6), "terreo")
    for p1, p2 in (((1, 1), (19, 1)), ((19, 1), (19, 13)), ((19, 13), (1, 13)), ((1, 13), (1, 1))):
        cena.parede("parede", p1, p2, "terreo")
        cena.parede("parede", p1, p2, "andar1")
    cena.parede("parede", (10, 7), (10, 11), "andar1")
    cena.luz((5, 3.5), 15, 30, "terreo", "#ff9933", "torch")
    cena.luz((15, 3.5), 15, 30, "terreo")
    cena.luz((10, 11), 15, 30, "terreo")
    cena.luz((15, 9), 20, 40, "andar1", "#66aaff")
    tok = f"{ASSETS}/tokens/goblin.webp"
    cena.token("Goblin de teste", tok, (8, 3), "terreo", goblin["_id"])
    cena.token("Goblin escondido", tok, (12, 3), "terreo", goblin["_id"], oculto=True)
    cena.token("Explorador (visão)", f"{ASSETS}/tokens/scout.webp", (9, 9), "terreo", goblin["_id"],
               disposicao=1, visao=60)
    cena.nota("Como conferir", (4.5, 10.5), "terreo", diario["_id"], pagina["_id"])
    cena.escada(ESCADA, ["terreo", "andar1"])

    pagina["text"]["content"] = (
        "<p>Abra a cena e selecione o token Explorador. Confira:</p><ol>"
        "<li>O fundo aparece, com grade alinhada, nos dois andares.</li>"
        "<li>As portas abrem. A trancada não abre para jogador. A secreta só aparece para o Mestre.</li>"
        "<li>Janela e terreno limitam a visão, a invisível deixa ver e não deixa passar, a cortina "
        "deixa passar e não deixa ver.</li>"
        "<li>A cena está escura e as luzes iluminam, uma delas como tocha.</li>"
        "<li>Mover o Explorador até a área ESCADA troca de andar.</li>"
        "<li>A nota abre esta página e um dos goblins está escondido.</li></ol>"
        f"<p>@UUID[Actor.{goblin['_id']}]{{Goblin de teste}} e @UUID[Scene.{cena.doc['_id']}]{{a cena}}.</p>")

    tab = tabela("TESTE-T", "SKT Teste: tabela", ["Neve", "Vento", "Pegadas de gigante"],
                 pastas["RollTable"]["_id"])
    mac = macro("TESTE-M", "SKT Teste: macro",
                'ui.notifications.info("SKT: a macro de teste funcionou.");', pastas["Macro"]["_id"])

    adv = aventura("teste-formato", "SKT Teste de formato (apagar depois)",
                   "<p>Aventura temporária para conferir o formato. Importe e siga o diário.</p>",
                   folders=list(pastas.values()), actors=[goblin], scenes=[cena.doc], journal=[diario],
                   tables=[tab], macros=[mac])
    saida = RAIZ / "fonte" / "skt-ato0" / "teste-formato.json"
    saida.write_text(json.dumps(adv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{saida.relative_to(RAIZ).as_posix()}: {len(cena.doc['walls'])} paredes, "
          f"{len(cena.doc['lights'])} luzes, {len(cena.doc['tokens'])} tokens, {len(goblin['items'])} itens no goblin")


if __name__ == "__main__":
    main()
