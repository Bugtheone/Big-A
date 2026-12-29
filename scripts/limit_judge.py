# -*- coding: utf-8 -*-
"""A股涨跌停/触板判定 · 定版脚本 (2026-12-29 口径修正版)

用法: python limit_judge.py 20261228 [20261229 ...]
输出: 每日 涨停数/跌停数/触板未封收数 + 明细 json (scratch)

口径 (2026-12-29 财联社池双源对照定谳):
- 涨停价 = ROUND_HALF_UP(昨收 * (1 + limit)); limit: 300/301/688/689 = 20%, 其余 = 10%
- **主板 ST 涨跌幅限制已为 10% (腾讯 f[47]/f[48] 实锚, 2026-12-29)**, 不再用旧规 5%
- 必须 Decimal.quantize ROUND_HALF_UP: python round 是银行家舍入+浮点误差
  (反例: 彩虹集团 003023 21.395 -> round()=21.39 漏判, HALF_UP=21.40 命中)
- 涨停: close == 涨停价; 跌停: close == 跌停价; 触板未封收: high >= 涨停价 且 close < 涨停价
- 财联社 broken 口径 = 曾封板后打开(收盘未封), 与「触板未封收」不同: 摸板未封不计
- 已知残差: 财联社池漏 ST海龙/亚钾国际/ST标准/ST新华锦 4 只真跌停(腾讯实锚)
"""
import json, io, sys, urllib.request
from decimal import Decimal, ROUND_HALF_UP

CFG = r"C:\Users\PC-One\opencode_dir\09_代码项目\grok_code\config\tushare_config.json"


def ts_post(token, api, **params):
    req = urllib.request.Request(
        "http://api.tushare.pro",
        data=json.dumps({"api_name": api, "token": token, "params": params, "fields": ""}).encode(),
        headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": "http://127.0.0.1:7897"}))
    return json.loads(opener.open(req, timeout=60).read().decode())


def limit_pct(ts_code):
    if ts_code[:6].startswith(("300", "301", "688", "689")):
        return 20
    return 10  # 主板含 ST = 10% (2026-12-29 实测定版)


def plimit(pre_close, pct):
    return float((Decimal(str(pre_close)) * (Decimal(1) + Decimal(str(pct)) / Decimal(100))
                  ).quantize(Decimal("0.01"), ROUND_HALF_UP))


def judge_day(token, ymd):
    daily = ts_post(token, "daily", trade_date=ymd, limit=6000)["data"]["items"]
    basic = ts_post(token, "stock_basic", exchange="", list_status="L", limit=6000)["data"]["items"]
    st_names = {b[0] for b in basic if "ST" in (str(b[2]) or "").upper()}
    ztp, dtp, brk = [], [], []
    for r in daily:
        ts, close, high, pre = r[0], r[5], r[3], r[6]
        if not pre or not close or pre <= 0:
            continue
        p = limit_pct(ts)
        lp, dp = plimit(pre, p), plimit(pre, -p)
        if abs(close - lp) < 0.001:
            ztp.append({"code": ts, "st": ts in st_names})
        if abs(close - dp) < 0.001:
            dtp.append({"code": ts, "st": ts in st_names})
        if high >= lp and close < lp:
            brk.append(ts)
    return {"date": ymd, "ztp": ztp, "dtp": dtp, "brk_touch": brk,
            "n": {"ztp": len(ztp), "dtp": len(dtp), "brk_touch": len(brk),
                  "ztp_st": sum(1 for z in ztp if z["st"]), "dtp_st": sum(1 for d in dtp if d["st"]),
                  "brk_rate": round(len(brk) / (len(ztp) + len(brk)), 3)}}


if __name__ == "__main__":
    days = sys.argv[1:] or ["20261229"]
    token = json.load(io.open(CFG, encoding="utf-8"))["token"]
    out = [judge_day(token, d) for d in days]
    for o in out:
        n = o["n"]
        print(f"{o['date']}: 涨停 {n['ztp']} (ST {n['ztp_st']}) / 跌停 {n['dtp']} (ST {n['dtp_st']}) / 触板未封 {n['brk_touch']} / 炸板率 {n['brk_rate']}")
    path = r"C:\Users\PC-One\AppData\Local\hermes\cache\scratch\limit_judge_out.json"
    io.open(path, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print("saved:", path)
