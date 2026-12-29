# -*- coding: utf-8 -*-
"""竞价时段(09:15-09:25)免费源探针：腾讯原串 / 上交所 yunhq / 深交所 getTimeData
用法：python probe_auction_20261230.py
输出逐次追加到 docs/竞价时段探针_20261230.txt
"""
import io, os, sys, time, datetime, urllib.request, urllib.error

OUT = r"C:\Users\PC-One\opencode_dir\09_代码项目\grok_code\docs\竞价时段探针_20261230.txt"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

def fetch(url, referer=None, enc="utf-8", timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **({"Referer": referer} if referer else {})})
    try:
        raw = urllib.request.urlopen(req, timeout=timeout).read()
        return raw.decode(enc, "replace")
    except Exception as e:
        return "ERR:%s:%s" % (type(e).__name__, str(e)[:120])

def snap():
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parts = ["\n===== %s =====" % ts]
    parts.append("[TENCENT sz002268] " + fetch("https://qt.gtimg.cn/q=sz002268", enc="gbk")[:900])
    parts.append("[TENCENT sh600000] " + fetch("https://qt.gtimg.cn/q=sh600000", enc="gbk")[:900])
    parts.append("[SSE yunhq 600000] " + fetch("http://yunhq.sse.com.cn:32041/v1/sh1/snap/600000", referer="https://www.sse.com.cn/")[:600])
    parts.append("[SZSE getTimeData 002268] " + fetch("https://www.szse.cn/api/market/ssjjhq/getTimeData?marketId=1&code=002268", referer="https://www.szse.cn/")[:900])
    s = "\n".join(parts)
    with io.open(OUT, "a", encoding="utf-8", newline="\n") as f:
        f.write(s + "\n")
    print(s[:300])

if __name__ == "__main__":
    # 若在 09:15-09:26 之间，按点位采样（覆盖 9:17 可撤单段、9:20 边界、9:24:30 不可撤、9:25:30 竞价结果）；否则只跑一次
    now = datetime.datetime.now()
    n = now.hour * 60 + now.minute
    if 555 <= n <= 566:
        SLEEPS = [150, 150, 150, 60]
        for i in range(5):
            snap()
            if i < len(SLEEPS):
                time.sleep(SLEEPS[i])
    else:
        snap()
        print("not auction window (now %s); single sample" % now.strftime("%H:%M"))
