"""Merkel 的 4 个入参 + 服务端重算值（批 S2j · TODO-271）。

## 为什么收敛到一处

裁决 **D2 = 乙（先算后填）** 之后，`merkel_integral` **必须**与 4 个入参
**成组**提交（否则服务端无法校验 ⇒ **422**）⇒ ⇒ ⇒ 多个测试文件都要用
**同一组**入参 ⇒ ⇒ ⇒ 抄 4 份 ⇒ ⇒ ⇒ 改一处漏一处 ⇒ ⇒ ⇒ 收敛到一处。

## 手算校核

`t1=40 / t2=30 / ia=80 / L/G=1.0 / 101325 Pa` ⇒ ⇒ ⇒
KaV/L = **0.9811336675149764**（见 `app/services/cool_tower/merkel.py` 的
docstring 手算段）⇒ ⇒ ⇒ 与 `calc_merkel_kav_l` 的输出**逐位相同**。
"""

from __future__ import annotations

__all__ = ["MERKEL_INPUTS", "MERKEL_KAV_L"]

#: 4 个入参（**键名 = ORM 列名** ⇒ 直接塞进 payload 即可）。
MERKEL_INPUTS: dict[str, float] = {
    "merkel_t1_c": 40.0,
    "merkel_t2_c": 30.0,
    "merkel_ia_kj_kg": 80.0,
    "merkel_l_g_ratio": 1.0,
}

#: 服务端重算值（**手算** ⇒ 与 `calc_merkel_kav_l` 的输出逐位相同）。
MERKEL_KAV_L = 0.9811336675149764
