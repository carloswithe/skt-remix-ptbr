"""Construtores dos documentos do Foundry 14.371 (dnd5e 6.1.2).

Segue o método do sombraneon-foundry: os documentos são gerados por código, com IDs
fixos, e nada precisa ser exportado do Foundry. Os campos estão descritos em
dados/formatos.md. Coordenadas de entrada em quadrados da grade.
"""
from ids import doc_id

MOD = "skt-remix-ptbr"
ASSETS = f"modules/{MOD}/assets"

# move, sight, light, sound (seção 9.2 das instruções) e extras
TIPOS_PAREDE = {
    "parede": (20, 20, 20, 20, {}),
    "porta": (20, 20, 20, 20, {"door": 1, "ds": 0}),
    "porta_trancada": (20, 20, 20, 20, {"door": 1, "ds": 2}),
    "porta_secreta": (20, 20, 20, 20, {"door": 2, "ds": 0}),
    "janela": (20, 30, 30, 20, {"threshold": {"light": 10, "sight": 10}}),
    "terreno": (20, 10, 10, 10, {}),
    "invisivel": (20, 0, 0, 0, {}),
    "cortina": (0, 20, 20, 0, {}),
}


def stats() -> dict:
    return {"coreVersion": "14.371", "systemId": "dnd5e", "systemVersion": "6.1.2"}


class Cena:
    """Uma cena com um ou mais níveis. 'chave' é o código da cena, por exemplo S1-02."""

    def __init__(self, chave: str, nome: str, largura: int, altura: int, quadrado: int = 100,
                 distancia: int = 5, escuridao: float = 0, luz_global: bool = True, miniatura: str | None = None):
        self.chave, self.q = chave, quadrado
        self.doc = {
            "_id": doc_id("scene", chave), "name": nome, "navigation": False,
            "width": largura, "height": altura, "padding": 0,
            "grid": {"type": 1, "size": quadrado, "distance": distancia, "units": "ft", "alpha": 0.15},
            "tokenVision": True, "fog": {"mode": 1},
            "environment": {"darknessLevel": escuridao, "globalLight": {"enabled": luz_global}},
            "initialLevel": None, "levels": [], "walls": [], "lights": [], "tokens": [], "notes": [],
            "regions": [], "tiles": [], "drawings": [], "sounds": [],
            "thumb": miniatura, "folder": None, "sort": 0, "ownership": {"default": 0},
            "flags": {MOD: {"code": chave}}, "_stats": stats(),
        }
        self._niveis: dict[str, dict] = {}
        self._n = 0

    def _id(self, tipo: str) -> str:
        self._n += 1
        return doc_id(tipo, f"{self.chave}|{self._n:04d}")

    def _px(self, v: float) -> int:
        return round(v * self.q)

    def nivel(self, slug: str, nome: str, imagem: str, base: int, topo: int) -> None:
        doc = {"_id": doc_id("level", f"{self.chave}|{slug}"), "name": nome,
               "elevation": {"bottom": base, "top": topo}, "background": {"src": imagem},
               "sort": len(self._niveis) * 100}
        self._niveis[slug] = doc
        self.doc["levels"].append(doc)
        self.doc["initialLevel"] = self.doc["initialLevel"] or doc["_id"]

    def _niveis_ids(self, slugs) -> list[str]:
        return [self._niveis[s]["_id"] for s in slugs]

    def parede(self, tipo: str, p1, p2, nivel: str) -> None:
        move, sight, light, sound, extra = TIPOS_PAREDE[tipo]
        self.doc["walls"].append({
            "_id": self._id("wall"), "c": [self._px(p1[0]), self._px(p1[1]), self._px(p2[0]), self._px(p2[1])],
            "levels": self._niveis_ids([nivel]), "move": move, "sight": sight, "light": light,
            "sound": sound, **extra})

    def luz(self, em, claro: int, penumbra: int, nivel: str, cor: str | None = None,
            animacao: str | None = None) -> None:
        config = {"bright": claro, "dim": penumbra}
        if cor:
            config["color"] = cor
        if animacao:
            config["animation"] = {"type": animacao, "speed": 3, "intensity": 3}
        self.doc["lights"].append({
            "_id": self._id("light"), "x": self._px(em[0]), "y": self._px(em[1]),
            "levels": self._niveis_ids([nivel]), "walls": True, "vision": False, "config": config})

    def token(self, nome: str, imagem: str, em, nivel: str, actor_id: str | None = None,
              disposicao: int = -1, oculto: bool = False, tamanho: float = 1, visao: int | None = None) -> None:
        doc = {
            "_id": self._id("token"), "name": nome, "actorId": actor_id, "actorLink": False,
            "x": self._px(em[0]), "y": self._px(em[1]), "level": self._niveis[nivel]["_id"],
            "elevation": self._niveis[nivel]["elevation"]["bottom"], "width": tamanho, "height": tamanho,
            "texture": {"src": imagem}, "disposition": disposicao, "hidden": oculto, "displayName": 20,
            "flags": {}}
        if visao is not None:
            doc["sight"] = {"enabled": True, "range": visao}
        self.doc["tokens"].append(doc)

    def nota(self, texto: str, em, nivel: str, journal_id: str, page_id: str) -> None:
        self.doc["notes"].append({
            "_id": self._id("note"), "entryId": journal_id, "pageId": page_id, "text": texto,
            "x": self._px(em[0]), "y": self._px(em[1]), "levels": self._niveis_ids([nivel]),
            "texture": {"src": "icons/svg/book.svg"}, "iconSize": 40, "fontSize": 28, "global": False})

    def escada(self, retangulo, niveis: list[str], nome: str = "Escada") -> None:
        """Região que troca de nível. retangulo = (x, y, largura, altura) em quadrados."""
        x, y, w, h = (self._px(v) for v in retangulo)
        alturas = [self._niveis[s]["elevation"] for s in niveis]
        self.doc["regions"].append({
            "_id": self._id("region"), "name": nome, "color": "#8844cc",
            "shapes": [{"type": "rectangle", "x": x, "y": y, "width": w, "height": h, "rotation": 0, "hole": False}],
            "elevation": {"bottom": min(a["bottom"] for a in alturas), "top": max(a["top"] for a in alturas)},
            "levels": self._niveis_ids(niveis), "visibility": 0,
            "behaviors": [{"_id": self._id("behavior"), "name": "Trocar de nível", "type": "changeLevel",
                           "system": {"movementActions": ["walk", "crawl", "climb", "jump", "fly", "swim"]},
                           "disabled": False}]})


def pasta(tipo: str, nome: str, chave: str, mae: str | None = None) -> dict:
    return {"_id": doc_id("folder", chave), "name": nome, "type": tipo, "folder": mae,
            "sorting": "a", "sort": 0, "color": None}


def pagina_texto(chave: str, nome: str, html: str, ordem: int) -> dict:
    return {"_id": doc_id("page", chave), "name": nome, "type": "text", "title": {"show": True, "level": 2},
            "text": {"format": 1, "content": html}, "sort": ordem * 100000, "ownership": {"default": -1}}


def journal(chave: str, nome: str, paginas: list[dict], pasta_id: str | None) -> dict:
    return {"_id": doc_id("journal", chave), "name": nome, "pages": paginas, "folder": pasta_id,
            "ownership": {"default": 0}, "flags": {MOD: {"code": chave}}, "_stats": stats()}


def tabela(chave: str, nome: str, resultados: list[str], pasta_id: str | None) -> dict:
    return {
        "_id": doc_id("table", chave), "name": nome, "formula": f"1d{len(resultados)}",
        "replacement": True, "displayRoll": True, "folder": pasta_id, "ownership": {"default": 0},
        "results": [{"_id": doc_id("result", f"{chave}|{i}"), "type": "text", "name": "", "description": texto,
                     "img": "icons/svg/d20-black.svg", "weight": 1, "range": [i, i], "drawn": False}
                    for i, texto in enumerate(resultados, 1)],
        "flags": {MOD: {"code": chave}}, "_stats": stats()}


def macro(chave: str, nome: str, comando: str, pasta_id: str | None) -> dict:
    return {"_id": doc_id("macro", chave), "name": nome, "type": "script", "scope": "global",
            "command": comando, "img": "icons/svg/dice-target.svg", "folder": pasta_id,
            "ownership": {"default": 0}, "flags": {MOD: {"code": chave}}, "_stats": stats()}


def aventura(chave: str, nome: str, descricao: str, ordem: int = 100, **colecoes) -> dict:
    ident = doc_id("adventure", chave)
    doc = {"_key": f"!adventures!{ident}", "_id": ident, "name": nome, "img": "icons/svg/book.svg",
           "caption": "", "description": descricao, "folder": None, "sort": ordem, "flags": {},
           "_stats": stats()}
    for c in ("folders", "actors", "items", "journal", "scenes", "tables", "macros", "playlists",
              "cards", "combats"):
        doc[c] = colecoes.get(c, [])
    return doc
