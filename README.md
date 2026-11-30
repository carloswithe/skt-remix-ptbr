# Storm King's Thunder: Remix PT-BR

Módulo de mesa para Foundry VTT: a aventura oficial *Storm King's Thunder* reorganizada com a estrutura do *Alexandrian Remix*, a pirâmide dos gigantes do deserto, seis arcos de dragão e cem mapas para a Fronteira Selvagem, tudo em português do Brasil.

> **Uso privado.** O pacote contém mapas e tokens oficiais. Não torne este repositório público, não adicione colaboradores e não compartilhe o zip.

| Item | Valor |
|---|---|
| ID do módulo | `skt-remix-ptbr` |
| Foundry VTT | v14 (referência 14.371) |
| Sistema | D&D Fifth Edition (`dnd5e`) 6.1.2, com **Rules Version** em **Legacy** (regras de 2014) |
| Mesa | 4 jogadores, níveis 1 a 12 (pode começar no 5) |
| Estado atual | Etapa 1 concluída. Em teste: o formato das cenas no v14 |

## Instalação

No Foundry, em **Módulos de complemento > Instalar módulo**, cole no campo *URL do manifesto*:

```
https://github.com/carloswithe/skt-remix-ptbr/releases/latest/download/module.json
```

O repositório é privado: sem um acesso autenticado ao GitHub, a URL responde *404*. O manifesto aponta o download para o `module.zip` da mesma release, então o método de acesso precisa valer para os dois arquivos.

**Alternativa manual (The Forge):** baixe o `module.zip` na [página de releases](https://github.com/carloswithe/skt-remix-ptbr/releases) e envie em **My Foundry > Summon Import Wizard**.

Depois, no mundo, ative o módulo em **Manage Modules**.

## Compêndios

Todos ficam na pasta **Storm King's Thunder** e só o Mestre os vê.

| Compêndio | Conteúdo previsto | Situação |
|---|---|---|
| `skt-ato0` | Sessão zero e Guia do Mestre: drive da história, relógios, pistas, facções | só a aventura de teste |
| `skt-ato1` | A Grande Agitação: Nightstone, Dripping Caves, torre de Zephyros | vazio |
| `skt-ato2` | Rumores: Bryn Shander, Goldenfields, Triboar | vazio |
| `skt-ato3` | Fronteira Selvagem: atlas do Norte, Eye of the All-Father, dirigível | vazio |
| `skt-ato4` | Lordes Gigantes: um documento por covil | vazio |
| `skt-ato5` | O Rei Desaparecido: Maelstrom e a teia do Kraken | vazio |
| `skt-ato6` | A Nova Ordning: covil de Iymrith e desfechos | vazio |
| `skt-dragoes` | A Corte das Escamas: um documento por dragão | vazio |
| `skt-mapas-fronteira` | 100 mapas do Capítulo 3, em pastas por região | vazio |

O que já vem no pacote: os 40 mapas oficiais (versão dos jogadores), 9 versões do Mestre e 196 tokens.

**Como usar (quando houver conteúdo):** abra o compêndio do ato, abra a aventura e use **Import**. Reimportar substitui os documentos de mesmo ID no mundo, então faça backup antes.

## Roteiro

- [x] 1. Fundação: estrutura, scripts, importação dos zips
- [ ] 2. Atos 0 e 1
- [ ] 3. Ato 2
- [ ] 4. Ato 3, base
- [ ] 5. Mapas do Capítulo 3, por região
- [ ] 6. Ato 4, um covil por vez
- [ ] 7. Atos 5 e 6
- [ ] 8. Arcos de dragão

### Teste de formato (v0.1.2)

Antes da etapa 2, importe do compêndio `skt-ato0` a aventura **SKT Teste de formato**, abra o diário **SKT Teste: como conferir** e siga a lista. Ela é temporária: depois do teste, apague no mundo as pastas **SKT Teste**.

Os documentos são gerados por código (`scripts/documentos.py`), sem arquivo modelo exportado do Foundry. Os campos estão em `dados/formatos.md`.

## Imagens

217 imagens a gerar no Magnific (121 mapas e 96 artes). Os mapas são battlemaps vistos de cima; as artes seguem um estilo pintado, de caricatura marcada e clima de lenda nórdica sombria. Três já foram aprovadas como referência: o mapa `C3-001` e os retratos `A1-5` e `A5-1`.

## Estrutura do repositório

```
skt-remix-ptbr/
├── CLAUDE.md                    regras do projeto
├── dados/                       tokens, grades, paredes, fichas e textos
├── fonte/                       um JSON por documento (origem dos compêndios)
│   └── _comum/                  atores, itens e tabelas usados em vários atos
├── modulo/skt-remix-ptbr/       module.json (assets e packs são gerados)
└── scripts/
    ├── ids.py                   IDs fixos de 16 caracteres
    ├── documentos.py            construtores de cena, journal, tabela, macro e aventura
    ├── srd.py                   copia monstros do SRD
    ├── teste_formato.py         aventura temporária de teste
    ├── importar_zips.py         mapas e tokens dos zips para o módulo
    ├── validar.py               conferências antes de compilar
    ├── compilar.mjs             gera os compêndios (LevelDB)
    └── empacotar.py             gera module.zip e module.json da release
```

Ficam fora do git: `entrada/` (documentos, livro, suplemento, zips e arte), `previa/`, `entrega/` e os arquivos gerados do módulo.

## Desenvolvimento

Requisitos: Node 22 ou mais novo, Python 3.11 ou mais novo e a pasta `entrada/` preenchida.

```
npm install
pip install -r requirements.txt
python scripts/importar_zips.py
python scripts/validar.py
node scripts/compilar.mjs
python scripts/empacotar.py
```

Rode sempre da raiz do projeto. A compilação apaga do pacote o que não está em `fonte/`, então nunca edite o compêndio direto.

## Publicando uma nova versão

1. Em `modulo/skt-remix-ptbr/module.json`, suba `version` e a versão dentro de `download`.
2. Rode a validação, a compilação e o empacotamento.
3. Faça o commit e o push.
4. Crie a release com os dois arquivos:

```
gh release create vX.Y.Z entrega/module.json entrega/module.zip
```

## Créditos e licença

*Storm King's Thunder* e *Dungeons & Dragons* são da Wizards of the Coast. *The Desert Giant's Plan* é de James Introcaso. A estrutura de pistas se inspira em *The Alexandrian Remix*, de Justin Alexander. Este projeto não é oficial, não tem licença de distribuição e existe só para a mesa do autor.
