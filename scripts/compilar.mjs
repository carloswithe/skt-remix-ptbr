// Gera os compêndios a partir de fonte/ (seção 5.3 das instruções).
// Rode sempre da raiz do projeto, com o Foundry fechado, depois de scripts/validar.py.
//   node scripts/compilar.mjs              todos os pacotes
//   node scripts/compilar.mjs skt-ato1     só os pacotes citados
import { compilePack } from "@foundryvtt/foundryvtt-cli";
import fs from "node:fs";

const base = "modulo/skt-remix-ptbr";
const mod = JSON.parse(fs.readFileSync(`${base}/module.json`, "utf8"));
const only = process.argv.slice(2);

const desconhecidos = only.filter(n => !mod.packs.some(p => p.name === n));
if (desconhecidos.length) throw new Error(`pacote inexistente: ${desconhecidos.join(", ")}`);

for (const p of mod.packs) {
  if (only.length && !only.includes(p.name)) continue;
  const src = `fonte/${p.name}`;
  if (!fs.existsSync(src)) { console.log(`sem fonte: ${p.name}`); continue; }
  await compilePack(src, `${base}/${p.path}`, { log: true, recursive: true });
  console.log(`compilado: ${p.name}`);
}
