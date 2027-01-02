# -*- coding: utf-8 -*-
"""从 git HEAD 的 article_content.py 同步并行工作线新增的文章到 extra_articles.json。

并行工作线有时直接把文章数据写进生成产物 tools/article_content.py 而未写数据源，
重建时会覆盖丢失。本脚本把 git 中已提交的文章与当前数据源比对，缺失的补进
extra_articles.json，供 build_article_content.py 生成时合并。
"""
import importlib.util
import json
import os
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
TMP = os.path.join(ROOT, "..", "_work", "_head_article_content.py")
OUT = os.path.join(TOOLS, "extra_articles.json")

src = subprocess.check_output(
    ["git", "show", "HEAD:tools/article_content.py"], cwd=ROOT
).decode("utf-8")
with open(TMP, "w", encoding="utf-8") as f:
    f.write(src)

spec = importlib.util.spec_from_file_location("head_ac", TMP)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# 主数据源 build_article_content.py 中的 slug 不进 extra，避免冗余与删稿被带回
import re
meta_src = open(os.path.join(TOOLS, "build_article_content.py"), encoding="utf-8").read()
main_slugs = set(re.findall(r'"slug":\s*"([^"]+\.html)"', meta_src))

# 保留已有 extra（可能含并行线文章），再补入 git 中不在主数据源的文章
extra = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else []
extra = [a for a in extra if a["slug"] not in main_slugs]
known = {a["slug"] for a in extra} | main_slugs
added = 0
for a in mod.ARTICLES:
    if a["slug"] in known:
        continue
    teaser = a.get("teaser", "")
    if len(teaser) > 16:
        a["teaser"] = teaser[:14] + "…"
    extra.append(a)
    known.add(a["slug"])
    added += 1

json.dump(extra, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("同步新增", added, "篇，extra 共", len(extra), "篇")
