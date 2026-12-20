"""Local aggregate graphics for academic reporting."""
import json

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.image import imread

from .loading import BASE_DIR, OUT

NAVY, PURPLE, BLUE, GRAY = "#0F172A", "#7C3AED", "#0284C7", "#475569"


def canvas(title, subtitle):
    fig = Figure(figsize=(12.8, 7.2), dpi=100, facecolor="#F1F5F9")
    logo = fig.add_axes([.035,.842,.058,.11])
    logo.imshow(imread(BASE_DIR/"assets/branding/logo_icon.png"))
    logo.set_axis_off()
    fig.text(.105,.905,"ReviewNexus AI",color=PURPLE,fontsize=15,weight="bold")
    fig.text(.95,.905,"ACADEMIC SAMPLE    /    PHASE 01",color=GRAY,fontsize=11,ha="right")
    fig.text(.05,.78,title,fontsize=23,color=NAVY,weight="bold")
    fig.text(.05,.72,subtitle,color=GRAY,fontsize=12)
    fig.text(.05,.04,"Local research only    /    Amazon and Flipkart collected reviews",color=GRAY,fontsize=10)
    return fig


def read(key):
    return pd.read_csv(OUT/(key+".csv"),encoding="utf-8-sig",keep_default_na=False)


def render():
    for key, title, metric in [("Q20","Satisfaction by product category","satisfied_pct"),
                               ("Q45","Detected complaints by category","complaint_pct")]:
        d = read(key).sort_values(metric)
        fig = canvas(title,"Share of accepted reviews in each category (%)    /    " +
                     ("Ratings 4 and 5" if key=="Q20" else "At least one heuristic label"))
        ax = fig.add_axes([.226,.126,.70,.53])
        bars = ax.barh(d.category,d[metric],color=PURPLE,height=.61)
        ax.bar_label(bars,fmt="%.2f%%",padding=6)
        ax.set_xlim(0,d[metric].max()*1.16)
        ax.spines[:].set_visible(False)
        fig.savefig(OUT/(metric+".png"))

    d = read("Q46").pivot(index="category",columns="issue",values="associations").fillna(0)
    fig = canvas("Where complaints cluster","Associations by category and issue. A review may contribute to several columns.")
    ax = fig.add_axes([.21,.205,.74,.455])
    ax.imshow(d,aspect="auto",cmap="Purples")
    ax.set_xticks(range(len(d.columns)),[s.replace(" ","\n") for s in d.columns],fontsize=9)
    ax.set_yticks(range(len(d)),d.index)
    for i,j in np.ndindex(d.shape):
        v = d.iloc[i,j]
        ax.text(j,i,str(int(v)),ha="center",va="center",color="white" if v>d.values.max()*.53 else NAVY)
    fig.savefig(OUT/"heatmap.png")

    d = read("Q43")
    fig = canvas("Complaint concentration","Purple bars show association counts. The blue line shows cumulative share (%).")
    ax = fig.add_axes([.09,.21,.81,.45])
    ax.bar(range(len(d)),d.n,color=PURPLE)
    ax.set_xticks(range(len(d)),[s.replace(" ","\n") for s in d.issue],fontsize=9)
    line = ax.twinx()
    line.plot(range(len(d)),d.cumulative_pct,"o-",color=BLUE,lw=3)
    line.set_ylim(0,105)
    fig.savefig(OUT/"pareto.png")

    d = read("Q48")
    fig = canvas("Monthly complaint signals","Amazon dated sample only. Flipkart dates unavailable. Small monthly samples can produce extreme rates.")
    ax = fig.add_axes([.09,.16,.83,.49])
    ax.plot(pd.to_datetime(d.month_start),d.complaint_pct,color=PURPLE,lw=2)
    ax.set_ylabel("Reviews with a detected issue (%)")
    fig.savefig(OUT/"monthly.png")

    result = json.loads((OUT/"model.json").read_text())
    fig = canvas("Validation performance by sentiment","F1 against rating proxies. Model selection uses validation results only.")
    ax = fig.add_axes([.11,.145,.8,.52])
    for i, (model, report) in enumerate(result["validation"].items()):
        bars = ax.bar(np.arange(4)+(i-1)*.24,[report[k]["f1-score"] for k in result["labels"]+["macro avg"]],
                      width=.22,label=model,color=[NAVY,BLUE,PURPLE][i])
        ax.bar_label(bars,fmt="%.3f",padding=3)
    ax.set_xticks(range(4),result["labels"]+["Macro F1"])
    ax.set_ylim(0,1.12)
    ax.legend(ncol=3,loc="upper center")
    fig.savefig(OUT/"models.png")
