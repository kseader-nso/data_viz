import os
os.environ["PATH"] += os.pathsep + "/opt/homebrew/bin" + os.pathsep + "/usr/local/bin"

################################################################
#### This is AI code ####

import sys
import textwrap
import pandas as pd
from graphviz import Digraph

csv_path = '/Users/kseader/Documents/GLI.csv'
df = pd.read_csv(csv_path, dtype=str).fillna("")

def wrap(text, width=45):
    return "\n".join(textwrap.wrap(text.strip(), width))

tree = Digraph()
tree.attr(rankdir="LR", ranksep="0.8", nodesep="0.08", ordering="out")
tree.attr("node", shape="box", style="rounded,filled", fontname="Helvetica", fontsize="11")
tree.attr("edge", color="gray50", arrowsize="0.6")
tree.node("root", "Derived Data Products", fillcolor="lightsteelblue")

for i, row in enumerate(df.itertuples(index=False)):
    product, legacy, *needs = row
    p = f"p{i}"
    not_legacy = "NOT GONG LEGACY" in legacy
    tree.node(p, wrap(product, 35), fillcolor="lightgray" if not_legacy else "lightblue")
    tree.edge("root", p)

    parent = p
    if legacy.strip():                      # middle level: legacy product
        parent = f"l{i}"
        tree.node(parent, wrap(legacy, 30),
                  fillcolor="lightgray" if not_legacy else "khaki")
        tree.edge(p, parent, weight="20")

    for j, need in enumerate(n for n in needs if n.strip()):
        leaf = f"r{i}_{j}"
        tree.node(leaf, wrap(need), fillcolor="white")
        tree.edge(parent, leaf)

for fmt in ("pdf", "png"):
    tree.format = fmt
    if fmt == "png":
        tree.attr(dpi="110")
    tree.render("GLI_tree", cleanup=True)

### finding connections ###


# theme -> phrases that signal it (edit these as you see fit)
themes = {
    "Image-angle / polar angle": ["image-angle", "angle accuracy"],
    "Solar-rotation removal":    ["solar-rotation", "solar-rotational"],
    "Network merging":           ["network-merged", "network merged", "nework merged", "network-calibrated"],
    "Velocity data":             ["velocity timeseries", "velocity calibration", "dopplergram", "mrvmt"],
    "Magnetogram data":          ["magnetogram"],
    "Magnetic zero point":       ["zero-bias", "zeropoint"],
    "Magnetic scaling":          ["magnetic scaling", "magnetic-scaling"],
    "Data (re)mapping/weighting":["(re)mapping"],
    "Pole filling":              ["pole filling"],
    "Duty cycle / data quality": ["duty cycle", "duty-cycle", "window-function"],
    "Long time series":          ["multiple months", "long-term", "gong-month"],
}

rows = {}
for r in df.itertuples(index=False):
    product, legacy, *needs = r
    text = " | ".join(needs).lower()
    rows[product] = {t: int(any(w in text for w in words)) for t, words in themes.items()}
m = pd.DataFrame.from_dict(rows, orient="index")
m.to_csv("GLI_matrix.csv", index_label="Product")

print("SHARED REQUIREMENTS")
for t in m.sum().sort_values(ascending=False).index:
    used = m.index[m[t] == 1]
    print(f"\n{t} ({len(used)})")
    for p in used:
        print("   ", p)

print("\nIDENTICAL REQUIREMENT PROFILES")
for key, g in m[m.sum(axis=1) > 0].groupby(list(m.columns)):
    if len(g) > 1:
        print("  -", "; ".join(g.index))

######### tree connection

import sys
import textwrap
import pandas as pd
from graphviz import Digraph

def wrap(text, width=45):
    return "\n".join(textwrap.wrap(text.strip(), width))

# leaf colors for shared themes (first match wins)
themes = [
    ("Image / polar angle", "#f4a6a6", ["image-angle", "angle accuracy"]),
    ("Solar-rotation removal", "#f9c98b", ["solar-rotation", "solar-rotational"]),
    ("Magnetic calibration", "#cdb4ea", ["zero-bias", "zeropoint", "magnetic scaling", "magnetic-scaling"]),
    ("Network-merged data", "#a8ddb5", ["network-merged", "network merged", "nework merged"]),
]
def theme_color(text):
    for _, color, words in themes:
        if any(w in text.lower() for w in words):
            return color
    return "white"

ids = {}

tree = Digraph()
tree.attr(rankdir="LR", ranksep="0.8", nodesep="0.08", ordering="out")
tree.attr("node", shape="box", style="rounded,filled", fontname="Helvetica", fontsize="11")
tree.attr("edge", color="gray50", arrowsize="0.6")
tree.node("root", "Derived Data Products", fillcolor="lightsteelblue")

for i, row in enumerate(df.itertuples(index=False)):
    product, legacy, *needs = row
    p = f"p{i}"
    ids[product] = p
    not_legacy = "NOT GONG LEGACY" in legacy
    tree.node(p, wrap(product, 35), fillcolor="lightgray" if not_legacy else "lightblue")
    tree.edge("root", p)

    parent = p
    if legacy.strip():                      # middle level: legacy product
        parent = f"l{i}"
        tree.node(parent, wrap(legacy, 30),
                  fillcolor="lightgray" if not_legacy else "khaki")
        tree.edge(p, parent, weight="20")

    for j, need in enumerate(n for n in needs if n.strip()):
        leaf = f"r{i}_{j}"
        tree.node(leaf, wrap(need), fillcolor=theme_color(need))
        tree.edge(parent, leaf)

# dashed arrows: dependencies stated in the spreadsheet
nmts = "Network Merged Spherical Harmonic Time Series"
coronal = "Global Coronal Magnetic Field Extrapolations"
deps = [(nmts, name) for name in ids
        if name.startswith("m-Averaged") or name == "Oscillation Mode Parameters"]
deps += [("Integral Carrington Rotation Magnetic Field Maps", coronal),
         ("Near-Real-Time (NRT) Carrington Rotation Magnetic Field Maps", coronal)]
for a, b in deps:
    if a in ids and b in ids:
        tree.edge(ids[a], ids[b], style="dashed", color="firebrick",
                  constraint="false", penwidth="1.5")

with tree.subgraph(name="cluster_key") as key:
    key.attr(label="Shared themes (dashed arrow = depends on)", fontname="Helvetica")
    for k, (label, color, _) in enumerate(themes):
        key.node(f"key{k}", label, fillcolor=color)

for fmt in ("pdf", "png"):
    tree.format = fmt
    if fmt == "png":
        tree.attr(dpi="110")
    tree.render("GLI_tree_connected", cleanup=True)