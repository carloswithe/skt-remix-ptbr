// M-02 Trecho de viagem: rola T-01 (pelo terreno) e verifica o corpo sem cabeça (T-03). Só o Mestre vê.
const MOD = "skt-remix-ptbr";
const tabelas = game.tables.filter(t => t.flags?.[MOD]?.code);
const terrenos = tabelas.filter(t => t.flags[MOD].code.startsWith("T-01-")).sort((a, b) => a.sort - b.sort);
const cabeca = tabelas.find(t => t.flags[MOD].code === "T-03");
if (!terrenos.length || !cabeca) return ui.notifications.warn("Importe a aventura do Ato 3: faltam as tabelas.");
const opcoes = terrenos.map(t => `<option value="${t.id}">${t.name.replace("T-01 · ", "")}</option>`).join("");
const id = await foundry.applications.api.DialogV2.wait({
  window: { title: "Trecho de viagem" },
  content: `<label>Terreno <select name="terreno">${opcoes}</select></label>`,
  buttons: [{ action: "rolar", label: "Rolar", callback: (e, b) => b.form.elements.terreno.value }],
  rejectClose: false
});
if (!id) return;
await game.tables.get(id).draw({ rollMode: CONST.DICE_ROLL_MODES.PRIVATE });
const d20 = await new Roll("1d20").evaluate();
await d20.toMessage({ flavor: "Corpo sem cabeça? (1 em d20)" }, { rollMode: CONST.DICE_ROLL_MODES.PRIVATE });
if (d20.total === 1) await cabeca.draw({ rollMode: CONST.DICE_ROLL_MODES.PRIVATE });
