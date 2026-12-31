// Prueba funcional de la lógica DOM sin un navegador instalado.
// No reemplaza la prueba visual/interacción real con Playwright.
const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

class Element {
  constructor(tag=""){this.tagName=tag;this.children=[];this.handlers={};this.value="";this.textContent="";this.style={setProperty:(k,v)=>{this.style[k]=v}};this.disabled=false}
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=items;}
  addEventListener(kind,fn){this.handlers[kind]=fn}
  setAttribute(k,v){this[k]=v}
  getAttribute(k){return this[k]}
  click(){this.handlers.click?.()}
}
function setup(negative=false){
  const elems=new Map();
  const document={getElementById:id=>{if(!elems.has(id))elems.set(id,new Element());return elems.get(id)},createElement:tag=>new Element(tag)};
  const blobs=[];
  const sandbox={window:{},document,Intl,Blob,setTimeout:()=>{},URL:{createObjectURL:blob=>{blobs.push(blob);return "blob:local"},revokeObjectURL:()=>{}}};
  const ctx=vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(__dirname,"..","dashboard","data.js"),"utf8"),ctx);
  if(negative){const data=sandbox.window.SALES_DATA;const col=data.fields.indexOf("margin_cents");for(const row of data.rows)row[col]=-Math.abs(row[col]);}
  vm.runInContext(fs.readFileSync(path.join(__dirname,"..","dashboard","app.js"),"utf8"),ctx);
  return {get:document.getElementById, dataset:sandbox.window.SALES_DATA, blobs};
}
test("indicadores iniciales, filtros y reinicio",()=>{
  const {get}=setup();
  const orders=get("orders").textContent;
  const scope=get("scope").textContent;
  assert.equal(orders.replace(/\D/g,""),"2400");
  assert.match(scope,/4[,.]?117/);
  assert.equal(get("categories").children.length,4);
  assert.equal(get("top").children.length,5);
  get("region").value="Norte";get("region").handlers.change();
  assert.notEqual(orders,get("orders").textContent);
  assert.notEqual(scope,get("scope").textContent);
  get("reset").click();
  assert.equal(get("scope").textContent,scope);
  assert.equal(get("orders").textContent,orders);
});
test("rango inválido y exportación CSV de subconjunto",async()=>{
  const {get,blobs,dataset}=setup();
  get("from").value="2026-12";get("to").value="2026-01";get("to").handlers.change();
  assert.equal(get("scope").textContent,"Rango de fechas inválido");
  assert.equal(get("download").disabled,true);
  get("reset").click();
  get("region").value="Sur";get("region").handlers.change();
  get("download").click();
  const csv=await blobs[0].text();
  const count=dataset.rows.filter(row=>row[dataset.fields.indexOf("region")]==="Sur").length;
  assert.equal(csv.trim().split("\r\n").length,count+1);
  assert.match(csv,/^"order_id","month_label"/);
});

test("margen negativo conserva magnitud y señal visual",()=>{
  const {get}=setup(true);
  const bar=get("trend").children[0].children[0].children[1];
  assert.equal(bar.className,"negative");
  assert.ok(parseFloat(bar.style.height)>0);
  const channel=get("channels").children[0].children[1].children[0];
  assert.equal(channel.className,"bar-fill negative");
  assert.ok(parseFloat(channel.style.width)>0);
});
