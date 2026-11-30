// M-03 Pista entregue: marca ou desmarca uma revelação no journal de pistas (J0.G3).
const MOD = "skt-remix-ptbr";
const journal = game.journal.find(j => j.flags?.[MOD]?.code === "J0.G3");
if (!journal) return ui.notifications.warn("Importe a aventura do Ato 0: falta o journal de pistas.");
const paginas = journal.pages.contents.sort((a, b) => a.sort - b.sort);
const opcoes = paginas.map(p => `<option value="${p.id}">${p.name}</option>`).join("");
const id = await foundry.applications.api.DialogV2.wait({
  window: { title: "Pista entregue" },
  content: `<label>Revelação <select name="pagina">${opcoes}</select></label>`,
  buttons: [{ action: "marcar", label: "Marcar ou desmarcar", callback: (e, b) => b.form.elements.pagina.value }],
  rejectClose: false
});
if (!id) return;
const pagina = journal.pages.get(id);
const marcada = pagina.name.startsWith("[entregue] ");
await pagina.update({ name: marcada ? pagina.name.slice(11) : `[entregue] ${pagina.name}` });
ui.notifications.info(marcada ? "Revelação desmarcada." : "Revelação marcada como entregue.");
