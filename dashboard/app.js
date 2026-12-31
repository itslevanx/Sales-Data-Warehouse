"use strict";
const $ = (id) => document.getElementById(id);
const dataset = window.SALES_DATA;
const rows = dataset.rows.map((row) => Object.fromEntries(dataset.fields.map((field, i) => [field, row[i]])));
const money = (cents) => new Intl.NumberFormat("es-PE", {style:"currency",currency:"PEN",maximumFractionDigits:0}).format(cents/100);
const moneyExact = (cents) => new Intl.NumberFormat("es-PE", {style:"currency",currency:"PEN"}).format(cents/100);
const num = (v) => new Intl.NumberFormat("es-PE").format(v);
const percent = (v) => new Intl.NumberFormat("es-PE", {style:"percent",maximumFractionDigits:1}).format(v);
const vals = (field) => [...new Set(rows.map(r => r[field]))].sort();
const monthNames = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Set","Oct","Nov","Dic"];
const monthLabel = (key) => monthNames[Number(key.slice(5))-1] + (allYears.length > 1 ? " "+key.slice(2,4): "");
const allMonths = vals("month_label"), allYears = [...new Set(allMonths.map(m => m.slice(0,4)))];
const selectors = ["region","category","channel","from","to"];
function addOption(el,value,label) {
  const option = document.createElement("option"); option.value=value; option.textContent=label; el.append(option);
}
for (const f of ["region","category","channel"]) for (const value of vals(f)) addOption($(f),value,value);
for (const m of allMonths) for (const f of ["from","to"]) addOption($(f),m,monthLabel(m));
function filterRows() {
  const from = $("from").value, to = $("to").value;
  if(from > to) return [];
  return rows.filter(r => (! $("region").value || r.region === $("region").value)
    && (! $("category").value || r.category === $("category").value)
    && (! $("channel").value || r.channel === $("channel").value)
    && r.month_label >= from && r.month_label <= to);
}
function group(rs, field) {
  const result = new Map();
  for (const r of rs) {
    const key = typeof field==="function" ? field(r) : r[field];
    if(!result.has(key)) result.set(key,{net:0,margin:0,units:0,orders:new Set()});
    const v=result.get(key); v.net+=r.net_cents; v.margin+=r.margin_cents; v.units+=r.quantity; v.orders.add(r.order_id);
  }
  return result;
}
function empty(id,msg="Sin ventas para los filtros actuales.") {
  const el=document.createElement("div"); el.className="empty"; el.textContent=msg; $(id).replaceChildren(el);
}
function drawBars(id,items,formatter,value,limit=items.length) {
  const host=$(id); host.replaceChildren(); if(!items.length){empty(id);return}
  const max=Math.max(...items.map(i=>Math.abs(value(i))),1);
  for(const [key,stats] of items.slice(0,limit)){
    const row=document.createElement("div");
    const head=document.createElement("div"); head.className="bar-head";
    const title=document.createElement("span"); title.textContent=key;
    const amount=document.createElement("span"); amount.textContent=formatter(stats); head.append(title,amount);
    const track=document.createElement("div"); track.className="bar-track";
    const fill=document.createElement("div"); fill.className="bar-fill"+(value([key,stats])<0?" negative":""); fill.style.width=Math.min(100,100*Math.abs(value([key,stats]))/max)+"%";
    track.append(fill);row.append(head,track);host.append(row);
  }
}
function drawTrend(rs) {
  const host=$("trend"); host.replaceChildren();
  const months=allMonths.filter(m=>m >= $("from").value && m <= $("to").value);
  if(!rs.length || !months.length){empty("trend");return}
  host.style.setProperty("--months",months.length);
  const groups=group(rs,"month_label");
  let highest=1;
  for(const stats of groups.values()) highest=Math.max(highest,Math.abs(stats.net),Math.abs(stats.margin));
  for(const key of months){
    const stats=groups.get(key)||{net:0,margin:0};
    const col=document.createElement("div");col.className="month";
    const stack=document.createElement("div");stack.className="bar-stack";
    stack.setAttribute("role","img"); stack.setAttribute("aria-label",key+": ventas "+moneyExact(stats.net)+", margen "+moneyExact(stats.margin));
    stack.title=stack.getAttribute("aria-label");
    for(const value of [stats.net,stats.margin]){
      const bar=document.createElement("i");bar.className=value<0?"negative":"";bar.style.height=Math.min(100,100*Math.abs(value)/highest)+"%";stack.append(bar);
    }
    const label=document.createElement("span");label.textContent=monthLabel(key);col.append(stack,label);host.append(col);
  }
}
function update(){
  const rs=filterRows(), totals=group(rs,()=>"_").get("_")||{net:0,margin:0,units:0,orders:new Set()};
  $("net").textContent=money(totals.net);$("margin").textContent=money(totals.margin);
  $("marginPct").textContent=totals.net ? percent(totals.margin/totals.net)+" de rentabilidad" : "Sin ventas";
  $("orders").textContent=num(totals.orders.size);$("units").textContent=num(totals.units)+" unidades";
  $("avg").textContent=moneyExact(totals.orders.size ? totals.net/totals.orders.size : 0);
  $("scope").textContent=$("from").value>$("to").value?"Rango de fechas inválido":num(rs.length)+" líneas de venta";
  drawTrend(rs);
  const ranked=(field)=>[...group(rs,field).entries()].sort((a,b)=>b[1].net-a[1].net||a[0].localeCompare(b[0]));
  drawBars("categories",ranked("category"),s=>money(s.net)+" · "+percent(totals.net?s.net/totals.net:0),x=>x[1].net);
  drawBars("top",ranked("product_name"),s=>money(s.net),x=>x[1].net,5);
  drawBars("channels",ranked("channel"),s=>percent(s.net?s.margin/s.net:0),x=>x[1].net?x[1].margin/x[1].net:0);
  const body=$("detail");body.replaceChildren();
  for(const [key,stats] of ranked(r=>r.region+" • "+r.channel)){
    const tr=document.createElement("tr");
    for(const val of [...key.split(" • "),num(stats.orders.size),moneyExact(stats.net),moneyExact(stats.margin)]){
      const td=document.createElement("td");td.textContent=val;tr.append(td);
    }body.append(tr);
  }
  if(!rs.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.textContent="Sin resultados";tr.append(td);body.append(tr)}
  $("download").disabled=!rs.length;
}
function reset(){
  for(const key of ["category","region","channel"])$(key).value="";
  $("from").value=allMonths[0];$("to").value=allMonths[allMonths.length-1];update();
}
for(const key of selectors)$(key).addEventListener("change",update);
$("reset").addEventListener("click",reset);
$("download").addEventListener("click",()=>{
  const csvCell=(val)=>'"'+String(val).replace(/"/g,'""')+'"';
  const fields=dataset.fields; const data=[fields,...filterRows().map(r=>fields.map(f=>r[f]))];
  const blob=new Blob(["\uFEFF"+data.map(r=>r.map(csvCell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="ventas_filtradas.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
});
reset();
