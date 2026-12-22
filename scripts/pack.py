#!/usr/bin/env python3
"""将手稿、配景和分层动作装进本地可播放的单文件 HTML。仅使用 Python 标准库。"""
import argparse, json, re, base64
from pathlib import Path
TEMPLATE=Path(__file__).resolve().parents[1]/"assets"/"theater.html"
def embed(file):
    raw=Path(file).read_bytes()
    if raw[:3]==b"\xff\xd8\xff": mime="jpeg"
    elif raw[:8]==b"\x89PNG\r\n\x1a\n":mime="png"
    elif raw.startswith(b'RIFF') and raw[8:12]==b'WEBP':mime="webp"
    else:raise ValueError("请使用 PNG、JPEG 或 WebP 图像")
    return "data:image/"+mime+";base64,"+base64.b64encode(raw).decode()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--photo",type=Path)
    ap.add_argument("--scene",type=Path,help="不含本地路径的 JSON 动作表")
    ap.add_argument("--background",type=Path)
    ap.add_argument("--sprite",nargs=2,action="append",metavar=("ID","IMAGE"),default=[])
    ap.add_argument("--title")
    ap.add_argument("--author")
    ap.add_argument("--repo")
    ap.add_argument("--seconds",type=float)
    ap.add_argument("--no-credit",action="store_true")
    ap.add_argument("--demo",action="store_true")
    ap.add_argument("--out",type=Path,required=True)
    v=ap.parse_args()
    if not v.demo and not v.photo:ap.error("请给 --photo，或指定 --demo 试映内置故事")
    if v.demo and (v.photo or v.scene or v.background or v.sprite):ap.error("内置故事和新画稿请分开使用")
    if v.out.suffix.lower() not in (".htm",".html") or v.out.resolve()==TEMPLATE:ap.error("请指定独立的 HTML 输出文件")
    cfg=json.loads(v.scene.read_text(encoding="utf-8-sig")) if v.scene else {}
    if not isinstance(cfg,dict):ap.error("动作文件应为 JSON 对象")
    if v.photo:cfg["photo"]=embed(v.photo)
    if v.background:cfg["background"]=embed(v.background)
    for name in ["title","author","seconds","repo"]:
        val=getattr(v,name)
        if val is not None:cfg[name]=val
    if v.no_credit: cfg["credit"]=False
    if "repo" in cfg and not re.fullmatch(r"https://github\.com/[A-Za-z0-9][\w-]*/[A-Za-z0-9][\w.-]*",cfg['repo'],re.ASCII):
        ap.error("仓库地址应为已核对的 https://github.com/所有者/仓库")
    if not v.demo and not cfg.get("title"):ap.error("请给 --title 或在动作表内填写片名")
    for key,png in v.sprite:
        item=next((z for z in cfg['layers'] if z['id']==key),None)
        if item is None:ap.error("找不到图层 "+key)
        item['image']=embed(png)
    template=TEMPLATE.read_text(encoding="utf-8")
    config=json.dumps(cfg,ensure_ascii=False,allow_nan=False).replace("<","\\u003c")
    prefix='<script id="scene" type="application/json">'
    html=template.replace(prefix+"{}",prefix+config,1)
    v.out.parent.mkdir(exist_ok=True,parents=True)
    v.out.write_text(html,encoding="utf-8")
    print(v.out)
    if not cfg.get('repo') and 'const source="";' in template and cfg.get('credit',True):
        print("本地试映，尚未绑定项目地址。")
if __name__=="__main__":main()
