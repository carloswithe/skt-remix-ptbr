# Formatos dos documentos (Foundry 14.371, dnd5e 6.1.2)

Não há arquivo modelo exportado: o projeto segue o método do `sombraneon-foundry` e gera os documentos por código (`scripts/documentos.py`). Como o SombraNeon é para o v13, os campos do v14 foram conferidos nestas fontes:

- `League-of-Foundry-Developers/foundry-vtt-types`, branch `14_371`, arquivos em `src/foundry/client/documents/`.
- `entrada/dnd5e-fonte` (release 6.1.2) para atores, itens e tabelas.

A confirmação final é a aventura de teste (`scripts/teste_formato.py`) importada no Foundry.

**Situação do teste no Foundry:** aguardando.

## Diferenças do v13 (SombraNeon) para o v14

| Documento | v13 | v14 |
|---|---|---|
| Cena: fundo | `background.src` | `levels[].background.src`, com `initialLevel` |
| Cena: `foreground`, `backgroundColor`, `templates` | existem | não existem na cena (cor e frente ficam no nível) |
| Parede, luz, nota, região | sem andar | `levels`: lista de IDs de nível |
| Token | sem andar | `level`: um ID de nível |

## Campos usados

- **Cena:** `_id, name, navigation, width, height, padding 0, grid{type,size,distance,units,alpha}, tokenVision, fog{mode}, environment{darknessLevel, globalLight{enabled}}, initialLevel, levels, walls, lights, tokens, notes, regions, tiles, drawings, sounds, thumb, folder, sort, ownership, flags, _stats`.
- **Nível:** `_id, name, elevation{bottom,top}, background{src}, sort`.
- **Parede:** `_id, c[x1,y1,x2,y2], levels, move, sight, light, sound, door, ds, threshold{light,sight}`.
- **Luz:** `_id, x, y, levels, walls, vision, config{bright,dim,color,animation{type,speed,intensity}}`.
- **Token:** `_id, name, actorId, actorLink, x, y, level, elevation, width, height, texture{src}, disposition, hidden, displayName, sight{enabled,range}`.
- **Nota:** `_id, entryId, pageId, text, x, y, levels, texture{src}, iconSize, fontSize, global`.
- **Região de escada:** `_id, name, color, shapes[rectangle], elevation, levels (os dois andares), visibility, behaviors[{type "changeLevel", system{movementActions}}]`.
- **Journal:** páginas com `type "text"`, `title{show,level}`, `text{format 1, content}`, `sort`, `ownership`.
- **Tabela:** resultados com `type "text"`, `description`, `range`, `weight`, `drawn`.
- **Macro:** `type "script"`, `scope "global"`, `command`.
- **Aventura:** documentos embutidos sem `_key`; só a aventura tem `_key`.

## Atores do SRD

`scripts/srd.py` copia o YAML do monstro, remove os `_key`, troca o `_id` do ator e mantém os IDs internos de itens e atividades.

## (conferir) no teste

- Se a região de escada troca de andar com a lista `movementActions` usada.
- Se `fog.mode` 1 mantém a névoa de exploração como esperado.
