#!/usr/bin/env python3
"""重新设计主界面背景：手机游戏 UI 背景，中心留白，低对比，边缘装饰。"""
import base64
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE, MODEL = "https://www.hfsyapi.cn", "gpt-image-2.5"
OUT = "/home/ubuntu/card/gacha/img/bg/raw2"
os.makedirs(OUT, exist_ok=True)

KEY = None
for line in open(os.path.expanduser("~/.dsh/vision.env"), encoding="utf-8"):
    if line.startswith("VISION_API_KEY="):
        KEY = line.split("=", 1)[1].strip().strip('"').strip("'")
assert KEY

TAIL = (
    "这是一张手机游戏的主界面 UI 背景图，不是插画。要求：竖版 9:16；"
    "构图必须为 UI 服务——画面正中间约 60% 的区域是干净柔和的渐变，尽量少的细节，"
    "所有装饰（光斑、云、晶体、纹样）只出现在四周边缘；"
    "整体低对比、明亮通透、色调统一、优雅高级，像精美的手机游戏启动页；"
    "绝对不要出现人物、动物、文字、logo、边框、按钮。"
)

JOBS = [
    ("bg2_aurora", """
     深紫到靛蓝的夜空，一条柔和的青绿色极光斜挂在画面右上，
     四周散落细小的星尘与金色微光，画面底部有一层很淡的云雾。
     中心区域是纯净的深紫蓝渐变。整体安静、高级。
    """),
    ("bg2_dawn", """
     清晨的云海之上：从蜜桃粉经淡紫过渡到薄荷青的天空，
     画面下缘是蓬松的云朵剪影，上缘有淡淡的光晕与几缕流云，
     边缘点缀着极少量细小的金色光点。中心是干净的柔和渐变。
    """),
    ("bg2_crystal", """
     柔和的粉紫色水晶洞窟：晶体只出现在画面左右两侧与顶部边缘，
     半透明的水晶内部有微弱的虹彩光，一束柔光从顶部斜射下来，
     中心区域被光照亮、干净通透。整体梦幻但克制。
    """),
    ("bg2_night", """
     深空蓝黑色的夜空：画面四周有稀疏的金色星点与柔和的星云，
     顶部边缘有一弯很淡的银河，底部是极淡的雾。
     中心几乎是纯色的深空渐变，安静、留白大。
    """),
]


def gen(prompt, out, retries=3):
    body = json.dumps({"model": MODEL, "messages": [{"role": "user",
        "content": prompt.strip() + "\n" + TAIL}], "stream": False}).encode()
    last = None
    for a in range(retries):
        try:
            req = urllib.request.Request(BASE + "/v1/chat/completions", data=body,
                headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=640) as r:
                d = json.loads(r.read())
            c = d["choices"][0]["message"]["content"]
            if not isinstance(c, str):
                c = json.dumps(c)
            m = re.search(r"data:image/\w+;base64,([A-Za-z0-9+/=]+)", c)
            if m:
                data = base64.b64decode(m.group(1))
            else:
                u = re.search(r"!\[[^\]]*\]\((https?://[^)]+)\)", c)
                if not u:
                    raise RuntimeError("无图:" + c[:120])
                rq = urllib.request.Request(u.group(1), headers={"User-Agent": "curl/8"})
                with urllib.request.urlopen(rq, timeout=240) as rr:
                    data = rr.read()
            if len(data) < 20000:
                raise RuntimeError("图太小")
            open(out + ".part", "wb").write(data)
            os.replace(out + ".part", out)
            return len(data)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(5 * (a + 1))
    raise RuntimeError(str(last)[:160])


def one(job):
    name, prompt = job
    p = f"{OUT}/{name}.png"
    if os.path.exists(p) and os.path.getsize(p) > 20000:
        return name, "skip"
    t = time.time()
    n = gen(prompt, p)
    return name, f"{n // 1024}KB {round(time.time() - t)}s"


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as ex:
        for k, v in ex.map(one, JOBS):
            print("✓", k, v, flush=True)
