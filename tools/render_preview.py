"""Render del informe estático usando exclusivamente los datos exportados."""
from collections import defaultdict
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT=Path(__file__).resolve().parents[1]
with (ROOT/"data/export/sales_powerbi.csv").open() as f:
    rows=list(csv.DictReader(f))

def fmt(x):
    return f"S/ {x:,.0f}"

def totals(field):
    out=defaultdict(lambda:[0,0])
    for r in rows:
        out[r[field]][0]+=int(r["net_cents"])/100
        out[r[field]][1]+=int(r["margin_cents"])/100
    return out

total=sum(int(r["net_cents"]) for r in rows)/100
margin=sum(int(r["margin_cents"]) for r in rows)/100
orders=len({r["order_id"] for r in rows})
fig=plt.figure(figsize=(13.5,7.4),facecolor="#0c101a",dpi=130)
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":"#e9edf7","axes.labelcolor":"#9eacc2","xtick.color":"#9eacc2","ytick.color":"#9eacc2","axes.edgecolor":"#293346"})
fig.text(.05,.94,"SALES DATA WAREHOUSE  /  2026",color="#77dcc4",weight="bold",fontsize=12)
fig.text(.05,.878,"Rendimiento comercial.",fontsize=31,weight="bold")
fig.text(.05,.835,"Modelo dimensional · Ventas sintéticas · Análisis local",color="#9eacc2",fontsize=12)
for x,title,value,sub in [
    (.05,"VENTAS NETAS",fmt(total),"Ingreso después de descuentos"),
    (.29,"MARGEN BRUTO",fmt(margin),f"{margin/total:.1%} de rentabilidad"),
    (.53,"PEDIDOS",f"{orders:,}","Pedidos únicos"),
    (.77,"TICKET MEDIO",f"S/ {total/orders:,.2f}","Ingreso por pedido"),
]:
    ax=fig.add_axes([x,.66,.18,.135]);ax.set_facecolor("#182131");ax.set_xticks([]);ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)
    ax.text(.07,.79,title,transform=ax.transAxes,fontsize=9,color="#9eacc2",weight="bold")
    ax.text(.07,.40,value,transform=ax.transAxes,fontsize=19,weight="bold",color="#77dcc4" if x==.05 else "#e9edf7")
    ax.text(.07,.12,sub,transform=ax.transAxes,fontsize=8,color="#9eacc2")
monthly=totals("month_label"); months=sorted(monthly); ind=range(len(months))
ax=fig.add_axes([.09,.145,.53,.39]);ax.set_facecolor("#0c101a")
ax.bar([i-.18 for i in ind],[monthly[m][0] for m in months],width=.35,label="Ventas netas",color="#9ca7fa")
ax.bar([i+.18 for i in ind],[monthly[m][1] for m in months],width=.35,label="Margen bruto",color="#77dcc4")
ax.set_xticks(list(ind),["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Set","Oct","Nov","Dic"] if len(months)==12 else months,fontsize=9)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"{v/1000:.0f}k"))
ax.grid(axis="y",color="#293346",linewidth=.7);ax.set_axisbelow(True)
for name in ["top","right"]:ax.spines[name].set_visible(False)
fig.text(.05,.592,"01 / EVOLUCIÓN MENSUAL",fontsize=13,weight="bold")
ax.legend(loc="upper left",frameon=False,labelcolor="#b8c5d9",fontsize=9)
categories=totals("category"); cats=sorted(categories,key=lambda k:categories[k][0])
bx=fig.add_axes([.76,.145,.20,.39]);bx.set_facecolor("#0c101a");bars=bx.barh(cats,[categories[k][0] for k in cats],color="#9ca7fa",height=.55)
bx.bar_label(bars,labels=[fmt(categories[k][0]) for k in cats],fontsize=9,color="#dce6f5",padding=6)
bx.set_xlim(0,max(v[0] for v in categories.values())*1.38)
bx.set_xticks([]);bx.tick_params(axis="y",length=0)
for s in bx.spines.values():s.set_visible(False)
fig.text(.69,.592,"02 / CATEGORÍAS",fontsize=13,weight="bold")
fig.text(.05,.04,"Vista estática generada desde sales_powerbi.csv  •  Datos ficticios, no un informe publicado de Power BI.",color="#9eacc2",fontsize=10)
fig.savefig(ROOT/"docs/preview.png",dpi=130,facecolor=fig.get_facecolor())
