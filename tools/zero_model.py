# -*- coding: utf-8 -*-
"""匹配随机零模型生成器（I1 · FLORA 模式在材料假设上的推广）。

场景：某来源（LLM/文献）提议「在位点 S 掺入元素 X、分数 f」能改善性能 P。
零模型：从**同一位点允许的元素池**里随机抽一个 ≠ X 的元素，保持同一分数 f 与
同一配位数——只有提议机制（如语言先验）与随机抽样的差别被保留，其余全部对齐。

诚实边界：
- 本工具只生成对照组合，不预测性能；性能判定属外协/公开数据核对。
- 元素池必须由领域规则预先写定并随预注册提交（否则零模型可被事后操纵）。
"""
import argparse
import json
import random
import sys


def matched_random(base, pool, n, seed):
    """base: {element: fraction}; pool: 该位点允许元素列表（含 base 的元素）。
    返回 n 个对照组合（元素 ≠ base 的任一元素，分数分布完全一致）。"""
    if not base or not pool:
        raise ValueError("base/pool 不能为空")
    fracs = list(base.values())
    base_els = set(base)
    pool = [e for e in pool if e not in base_els]
    if not pool:
        raise ValueError("元素池剔除 base 元素后为空：零模型不可构造")
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        # 无放回抽取与 base 元素数相同的元素数（保持配位数），分数打乱对齐
        els = rng.sample(pool, k=min(len(fracs), len(pool)))
        fr = fracs[:]
        rng.shuffle(fr)
        comp = {e: f for e, f in zip(els, fr)}
        # 归一化（浮点安全）
        s = sum(comp.values())
        out.append({e: round(f / s, 6) for e, f in comp.items()})
    return out


def selftest():
    base = {"W": 0.5, "Nb": 0.5}
    pool = ["W", "Nb", "Mo", "Ta", "V", "Ti"]
    a = matched_random(base, pool, 5, seed=42)
    b = matched_random(base, pool, 5, seed=42)
    assert a == b, "同种子必须可复现"
    for comp in a:
        assert not (set(comp) & {"W", "Nb"}), "零模型不得包含 base 元素 %r" % comp
        assert abs(sum(comp.values()) - 1.0) < 1e-3, "分数须归一 %r" % comp
    try:
        matched_random(base, ["W", "Nb"], 1, seed=0)
        raise AssertionError("池剔除后为空应报错")
    except ValueError:
        pass
    print("selftest OK: %d 个对照组合，可复现、排除 base、归一化" % len(a))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help='基线组合 JSON，如 {"W":0.5,"Nb":0.5}')
    ap.add_argument("--pool", required=True, help="位点允许元素池，逗号分隔")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--seed", type=int, required=True, help="种子必须来自预注册")
    a = ap.parse_args()
    print(json.dumps(matched_random(json.loads(a.base), [e.strip() for e in a.pool.split(",")],
                                    a.n, a.seed), ensure_ascii=False, indent=1))
