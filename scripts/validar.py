"""Verificações da seção 15.1 de entrada/docs/03-instrucoes-foundry.md.

Uso:
    python scripts/validar.py [--raiz <pasta do projeto>]

Sai com código 1 se houver erro. Avisos não impedem a compilação.

Sobre IDs repetidos: o Foundry exige ID único entre irmãos (a mesma coleção do mesmo
documento pai). Cópias de um monstro do SRD repetem os IDs dos itens internos em atores
diferentes, e atores compartilhados se repetem entre aventuras. Isso não é erro.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

MODULO = "skt-remix-ptbr"
PREFIXO = f"modules/{MODULO}/"
RE_ID = re.compile(r"^[A-Za-z0-9]{16}$")
RE_ASSET = re.compile(re.escape(PREFIXO) + r"[^\"'<>()\[\]{}]+?\.(?:webp|png|jpe?g|svg|webm|mp4|ogg|mp3|opus)",
                      re.IGNORECASE)
RE_UUID = re.compile(r"@UUID\[([^\]]+)\]")
TRAVESSOES = ("—", "–")
TIPOS = {"actors": "Actor", "items": "Item", "journal": "JournalEntry", "scenes": "Scene",
         "tables": "RollTable", "macros": "Macro", "playlists": "Playlist", "cards": "Cards",
         "combats": "Combat"}
COLECOES_AVENTURA = ["folders", *TIPOS]
COLECOES_CENA = ["levels", "walls", "lights", "tokens", "notes", "regions", "tiles", "drawings",
                 "sounds", "templates"]
# totais da seção 15.2 do arquivo 01 (cenas inclui a tela de abertura)
TOTAIS = {"cenas": 164, "tabelas": 10, "handouts": 18}


class Validador:
    def __init__(self, raiz: Path):
        self.raiz = raiz
        self.base = raiz / "modulo" / MODULO
        self.fonte = raiz / "fonte"
        self.erros: list[str] = []
        self.avisos: list[str] = []
        self.arquivos_modulo = {p.relative_to(self.base).as_posix()
                                for p in (self.base / "assets").rglob("*") if p.is_file()}
        self.ids: dict[str, set[str]] = {t: set() for t in TIPOS.values()}
        self.paginas: set[tuple[str, str]] = set()
        self.por_pacote: dict[str, set[tuple[str, str]]] = {}
        self.links: list[tuple[str, str, str]] = []
        self.contagem: dict[str, Counter] = {}
        self.cenas, self.tabelas, self.handouts = set(), set(), set()

    def erro(self, onde, msg):
        self.erros.append(f"{onde}: {msg}")

    def aviso(self, onde, msg):
        self.avisos.append(f"{onde}: {msg}")

    def rel(self, caminho: Path) -> str:
        try:
            return caminho.resolve().relative_to(self.raiz.resolve()).as_posix()
        except ValueError:
            return str(caminho)

    def ler_json(self, caminho: Path):
        try:
            doc = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.erro(self.rel(caminho), f"não foi possível ler: {e}")
            return None
        if not isinstance(doc, dict):
            self.erro(self.rel(caminho), "o arquivo precisa conter um único documento")
            return None
        return doc

    # Percorre todo o documento: IDs, travessões, caminhos de arquivo e links.
    def percorrer(self, no, onde: str, pacote: str):
        if isinstance(no, dict):
            if "_id" in no and not (isinstance(no["_id"], str) and RE_ID.match(no["_id"])):
                self.erro(onde, f"_id inválido: {no['_id']!r}")
            for chave, valor in no.items():
                if isinstance(valor, list):
                    ids = [v["_id"] for v in valor if isinstance(v, dict) and isinstance(v.get("_id"), str)]
                    for repetido, n in Counter(ids).items():
                        if n > 1:
                            self.erro(onde, f"_id {repetido} repetido {n} vezes em '{chave}'")
                self.percorrer(valor, onde, pacote)
        elif isinstance(no, list):
            for item in no:
                self.percorrer(item, onde, pacote)
        elif isinstance(no, str):
            self.texto(no, onde, pacote)

    def texto(self, s: str, onde: str, pacote: str):
        if any(t in s for t in TRAVESSOES):
            pos = next(i for i, c in enumerate(s) if c in TRAVESSOES)
            self.erro(onde, f"travessão no texto: '{s[max(0, pos - 25):pos + 25]}'")
        caminhos = [s] if s.startswith(PREFIXO) else [m.group(0) for m in RE_ASSET.finditer(s)]
        for caminho in caminhos:
            interno = caminho[len(PREFIXO):]
            if interno not in self.arquivos_modulo:
                certo = next((a for a in self.arquivos_modulo if a.lower() == interno.lower()), None)
                detalhe = f" (existe como {certo})" if certo else ""
                self.erro(onde, f"arquivo não existe: {caminho}{detalhe}")
        for alvo in RE_UUID.findall(s):
            self.links.append((alvo, onde, pacote))

    def exigir_stats(self, doc, onde):
        if not doc.get("_stats", {}).get("coreVersion"):
            self.erro(onde, "falta _stats no documento de topo")

    def sem_key(self, no, onde):
        if isinstance(no, dict):
            if "_key" in no:
                self.erro(onde, f"documento embutido não pode ter _key: {no['_key']}")
            for valor in no.values():
                self.sem_key(valor, onde)
        elif isinstance(no, list):
            for item in no:
                self.sem_key(item, onde)

    def cena(self, cena, onde):
        nome = f"{onde} [{cena.get('name', cena.get('_id'))}]"
        if cena.get("padding") != 0:
            self.erro(nome, f"padding precisa ser 0, está {cena.get('padding')!r}")
        niveis = {n.get("_id") for n in cena.get("levels", [])}
        if not niveis:
            self.erro(nome, "cena sem nível")
        if cena.get("initialLevel") not in niveis:
            self.erro(nome, f"initialLevel inválido: {cena.get('initialLevel')!r}")
        largura, altura = cena.get("width"), cena.get("height")
        if not (largura and altura):
            self.erro(nome, "cena sem width ou height")
            return
        for parede in cena.get("walls", []):
            c = parede.get("c", [])
            if len(c) != 4 or not all(isinstance(v, int) for v in c):
                self.erro(nome, f"parede {parede.get('_id')} sem 4 inteiros em 'c'")
            elif not all(0 <= x <= largura for x in c[0::2]) or not all(0 <= y <= altura for y in c[1::2]):
                self.erro(nome, f"parede {parede.get('_id')} fora da imagem: {c}")
        for luz in cena.get("lights", []):
            if not (0 <= luz.get("x", -1) <= largura and 0 <= luz.get("y", -1) <= altura):
                self.erro(nome, f"luz {luz.get('_id')} fora da imagem")
        for colecao in ("walls", "lights", "notes", "regions"):
            for item in cena.get(colecao, []):
                usados = item.get("levels") or []
                if not usados:
                    self.erro(nome, f"{colecao} {item.get('_id')} sem 'levels'")
                for nivel in usados:
                    if nivel not in niveis:
                        self.erro(nome, f"{colecao} {item.get('_id')} aponta para nível inexistente {nivel}")
        for token in cena.get("tokens", []):
            if token.get("level") not in niveis:
                self.erro(nome, f"token {token.get('_id')} sem 'level' válido")

    def registrar(self, colecao, doc, pacote):
        tipo = TIPOS[colecao]
        ident = doc.get("_id")
        self.ids[tipo].add(ident)
        self.por_pacote.setdefault(pacote, set()).add((tipo, ident))
        self.contagem.setdefault(pacote, Counter())[colecao] += 1
        for pagina in doc.get("pages", []) if colecao == "journal" else []:
            self.paginas.add((ident, pagina.get("_id")))
        codigo = doc.get("flags", {}).get(MODULO, {}).get("code", "")
        if colecao == "scenes":
            self.cenas.add(ident)
        elif colecao == "tables":
            self.tabelas.add(ident)
        elif colecao == "journal" and str(codigo).startswith("H-"):
            self.handouts.add(ident)

    def aventura(self, doc, caminho: Path, pacote: str):
        onde = self.rel(caminho)
        if doc.get("_key") != f"!adventures!{doc.get('_id')}":
            self.erro(onde, f"_key deveria ser !adventures!{doc.get('_id')}, está {doc.get('_key')!r}")
        self.exigir_stats(doc, onde)
        colecoes: dict[str, list] = {}
        for colecao in COLECOES_AVENTURA:
            colecoes[colecao] = []
            for item in doc.get(colecao, []):
                if isinstance(item, str):
                    arquivo = caminho.parent / item
                    if not arquivo.is_file():
                        self.erro(onde, f"arquivo referenciado não existe: {item}")
                        continue
                    exato = arquivo.resolve()
                    if exato.name != Path(item).name:
                        self.erro(onde, f"maiúsculas diferentes na referência: {item}")
                    item = self.ler_json(arquivo)
                    if item is None:
                        continue
                    if "_key" in item:
                        self.erro(self.rel(arquivo), "arquivo compartilhado não pode ter _key na raiz")
                    item = {k: v for k, v in item.items() if k != "_key"}
                    self.percorrer(item, self.rel(arquivo), pacote)
                else:
                    self.percorrer(item, onde, pacote)
                self.sem_key(item, onde)
                colecoes[colecao].append(item)
            ids = Counter(d.get("_id") for d in colecoes[colecao])
            for repetido, n in ids.items():
                if n > 1:
                    self.erro(onde, f"_id {repetido} repetido {n} vezes em '{colecao}'")
        # o restante do documento (nome, imagem, descrição)
        self.percorrer({k: v for k, v in doc.items() if k not in COLECOES_AVENTURA}, onde, pacote)
        self.referencias(colecoes, onde)
        for colecao in TIPOS:
            for item in colecoes[colecao]:
                self.registrar(colecao, item, pacote)
        for cena in colecoes["scenes"]:
            self.cena(cena, onde)

    def referencias(self, colecoes, onde):
        pastas = {p.get("_id") for p in colecoes["folders"]}
        atores = {a.get("_id") for a in colecoes["actors"]}
        journals = {j.get("_id"): {p.get("_id") for p in j.get("pages", [])} for j in colecoes["journal"]}
        for nome, docs in colecoes.items():
            for d in docs:
                if d.get("folder") and d["folder"] not in pastas:
                    self.erro(onde, f"{nome} '{d.get('name')}': pasta inexistente {d['folder']}")
        for cena in colecoes["scenes"]:
            for token in cena.get("tokens", []):
                if token.get("actorId") and token["actorId"] not in atores:
                    self.erro(onde, f"cena '{cena.get('name')}': actorId inexistente {token['actorId']}")
            for nota in cena.get("notes", []):
                entrada, pagina = nota.get("entryId"), nota.get("pageId")
                if entrada and entrada not in journals:
                    self.erro(onde, f"cena '{cena.get('name')}': entryId inexistente {entrada}")
                elif pagina and pagina not in journals.get(entrada, set()):
                    self.erro(onde, f"cena '{cena.get('name')}': pageId inexistente {pagina}")

    def pacote_de_cenas(self, arquivos, pacote):
        docs = [(a, d) for a in arquivos if (d := self.ler_json(a)) is not None]
        pastas = {d.get("_id") for _, d in docs if str(d.get("_key", "")).startswith("!folders!")}
        chaves = Counter(d.get("_key") for _, d in docs)
        for chave, n in chaves.items():
            if chave and n > 1:
                self.erro(f"fonte/{pacote}", f"_key repetida: {chave}")
        for caminho, doc in docs:
            onde = self.rel(caminho)
            self.percorrer(doc, onde, pacote)
            self.exigir_stats(doc, onde)
            if doc.get("folder") and doc["folder"] not in pastas:
                self.erro(onde, f"pasta inexistente {doc['folder']}")
            ident = doc.get("_id")
            if doc.get("_key") == f"!folders!{ident}":
                continue
            if doc.get("_key") != f"!scenes!{ident}":
                self.erro(onde, f"_key ausente ou incoerente: {doc.get('_key')!r}")
            for colecao in COLECOES_CENA:
                for item in doc.get(colecao, []):
                    esperado = f"!scenes.{colecao}!{ident}.{item.get('_id')}"
                    if item.get("_key") != esperado:
                        self.erro(onde, f"_key deveria ser {esperado}, está {item.get('_key')!r}")
                    for comp in item.get("behaviors", []) if colecao == "regions" else []:
                        esperado = f"!scenes.regions.behaviors!{ident}.{item.get('_id')}.{comp.get('_id')}"
                        if comp.get("_key") != esperado:
                            self.erro(onde, f"_key deveria ser {esperado}, está {comp.get('_key')!r}")
            for token in doc.get("tokens", []):
                if token.get("actorId"):
                    self.aviso(onde, "token com actorId em pacote de cenas: o ator não vem junto")
            self.cena(doc, onde)
            self.registrar("scenes", doc, pacote)

    def verificar_links(self):
        for alvo, onde, pacote in self.links:
            partes = alvo.split("#")[0].split(".")
            if partes[0] == "":
                continue  # link relativo ao próprio journal
            if partes[0] == "Compendium":
                if len(partes) < 5 or partes[1] != MODULO:
                    continue  # compêndios do sistema ou de terceiros
                if (partes[3], partes[4]) not in self.por_pacote.get(partes[2], set()):
                    self.erro(onde, f"link para documento fora do pacote {partes[2]}: {alvo}")
                continue
            if len(partes) < 2 or partes[0] not in self.ids:
                self.erro(onde, f"link em formato desconhecido: {alvo}")
            elif partes[1] not in self.ids[partes[0]]:
                self.erro(onde, f"link para ID que não existe no projeto: {alvo}")
            elif len(partes) >= 4 and partes[2] == "JournalEntryPage" and (partes[1], partes[3]) not in self.paginas:
                self.erro(onde, f"link para página que não existe: {alvo}")

    def executar(self):
        try:
            modulo = json.loads((self.base / "module.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.erro("module.json", f"inválido: {e}")
            return
        if modulo.get("id") != MODULO:
            self.erro("module.json", f"id precisa ser {MODULO}")
        pacotes = modulo.get("packs", [])
        nomes = Counter(p["name"] for p in pacotes)
        for nome, n in nomes.items():
            if n > 1:
                self.erro("module.json", f"pacote repetido: {nome}")
        for p in pacotes:
            if p.get("path") != f"packs/{p['name']}":
                self.erro("module.json", f"path inesperado no pacote {p['name']}: {p.get('path')}")
        self.percorrer(modulo, "module.json", "")

        for p in pacotes:
            pasta = self.fonte / p["name"]
            if not pasta.is_dir():
                self.aviso(p["name"], "sem pasta em fonte/")
                continue
            self.contagem.setdefault(p["name"], Counter())
            arquivos = sorted(pasta.rglob("*.json"))
            if p["type"] == "Scene":
                self.pacote_de_cenas(arquivos, p["name"])
                continue
            for arquivo in arquivos:
                doc = self.ler_json(arquivo)
                if doc is None:
                    continue
                if "_key" not in doc:
                    self.erro(self.rel(arquivo), "sem _key: o compilador ignoraria este arquivo")
                    continue
                self.contagem[p["name"]]["aventuras"] += 1
                self.aventura(doc, arquivo, p["name"])

        for arquivo in sorted((self.fonte / "_comum").rglob("*.json")):
            doc = self.ler_json(arquivo)
            if doc is not None and "_key" in doc:
                self.erro(self.rel(arquivo), "arquivo compartilhado não pode ter _key na raiz")
        for arquivo in sorted((self.raiz / "dados" / "texto").rglob("*.md")):
            if any(t in arquivo.read_text(encoding="utf-8") for t in TRAVESSOES):
                self.erro(self.rel(arquivo), "travessão no texto")
        self.verificar_links()

    def relatorio(self) -> int:
        print("Contagem por pacote")
        for pacote, c in self.contagem.items():
            detalhe = ", ".join(f"{k} {v}" for k, v in sorted(c.items())) or "vazio"
            print(f"  {pacote}: {detalhe}")
        atuais = {"cenas": len(self.cenas), "tabelas": len(self.tabelas), "handouts": len(self.handouts)}
        print("Totais (atual / previsto no 01): " +
              ", ".join(f"{k} {atuais[k]}/{v}" for k, v in TOTAIS.items()))
        for a in dict.fromkeys(self.avisos):
            print(f"AVISO {a}")
        for e in dict.fromkeys(self.erros):
            print(f"ERRO  {e}")
        print(f"{len(set(self.erros))} erro(s), {len(set(self.avisos))} aviso(s)")
        return 1 if self.erros else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parent.parent)
    v = Validador(ap.parse_args().raiz)
    v.executar()
    return v.relatorio()


if __name__ == "__main__":
    sys.exit(main())
