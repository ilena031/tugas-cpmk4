"""Hitung suara survei Google Form.

Masukan:
  data/survey/responses.csv  -> ekspor jawaban (Google Sheets: File > Download > CSV).
                               Kolom pertanyaan berjudul "Gambar <n>: versi mana ...".
  outputs/survey/form_urutan.csv, KUNCI_jangan_dibagikan.csv -> dibuat run_all.py.
Keluaran: tabel suara per adegan x varian.
"""
import re

import pandas as pd


def tally(responses_csv, order_csv, key_csv):
    resp = pd.read_csv(responses_csv)
    order = pd.read_csv(order_csv).set_index("gambar")["scene"]
    key = pd.read_csv(key_csv).set_index(["scene", "option"])["variant"]
    rows = []
    for col in resp.columns:
        m = re.match(r"\s*Gambar\s+(\d+)", col)
        if not m:
            continue
        scene = order[int(m.group(1))]
        for letter in resp[col].dropna().astype(str).str.strip():
            rows.append({"scene": scene, "option": letter, "variant": key[(scene, letter)]})
    votes = pd.DataFrame(rows)
    table = votes.pivot_table(index="scene", columns="variant", aggfunc="size", fill_value=0)
    table = table.reindex(columns=sorted(key.unique()), fill_value=0)   # varian tanpa suara tetap tampil
    table.loc["TOTAL"] = table.sum()
    return table, len(resp)
