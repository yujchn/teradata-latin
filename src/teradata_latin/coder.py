# -*- coding: utf-8 -*-
"""Teradata LATIN 中文编解码器。

背景
----
Teradata 的 LATIN 字符集列中经常直接存放 GBK 编码的中文（历史 ETL 经
CLIENT_CHARSET=GBK 的 JDBC 会话直通写入）。当使用 teradatasql（固定 UTF-8
会话，无 charset 参数）读取时，服务端按 Teradata LATIN 代码页逐字节映射到
Unicode，GBK 双字节序列中落在 0x80-0x9F / 0xD0-0xFE 等区间的字节会变成
不同的码位（如 0xD0 -> U+00F0、0xB8 -> U+0160），中文变成乱码。

本模块提供两个方向的转换：

* ``decode_td_latin``：把读出乱码还原为正确中文（等效生产环境
  ``CHARSET=GBK`` JDBC 会话的读取结果）。
* ``encode_td_latin``：把中文编码为可嵌入 SQL 的字符串字面量，服务端
  ``UNICODE_TO_LATIN`` 会将其转回原始 GBK 字节，使比较/过滤语义与生产一致。

使用场景
--------
>>> from teradata_latin import decode_td_latin, encode_td_latin
>>> decode_td_latin("\u00d3\u00f0")          # Teradata 读出的乱码
'有'
>>> encode_td_latin("0未逾期")                  # 嵌入 SQL 的中文字面量
'0ÎÝÓâÆÚ'
>>> sql = "SELECT ... WHERE AR_Overdue_Mth IN ('%s','')" % encode_td_latin('0未逾期')
"""
from .mapping import TDBYTE_TO_UNICODE, UNICODE_TO_TDBYTE

__all__ = ["decode_td_latin", "encode_td_latin", "TDLatinCoder"]


def decode_td_latin(text, errors="replace"):
    """Teradata LATIN 读出乱码 -> 正确中文（GBK 字节还原）。

    参数
    ----
    text : str
        teradatasql（UTF-8 会话）读出的字符串，字符均为单字节码位。
    errors : str
        "replace"：无法映射的字符保留原样（默认，安全降级）；
        "strict"：遇到无法映射的字符抛 ValueError。

    返回
    ----
    str : 还原后的中文（GBK 解码）。若输入为纯 ASCII/普通文本，原样返回。
    """
    if not text:
        return text
    if errors not in ("replace", "strict"):
        raise ValueError("errors 仅支持 'replace' / 'strict'")
    raw = bytearray()
    for ch in text:
        o = ord(ch)
        b = UNICODE_TO_TDBYTE.get(o)
        if b is not None:
            raw.append(b)
        elif o <= 0xFF:
            raw.append(o)
        elif errors == "replace":
            return text  # 含超出单字节范围的字符，判定非 TD LATIN 乱码，原样返回
        else:
            raise ValueError(f"字符 U+{o:04X} 不在 TD LATIN 映射表内")
    try:
        return bytes(raw).decode("gbk")
    except UnicodeDecodeError:
        if errors == "strict":
            raise
        return text


def encode_td_latin(text, errors="strict"):
    """中文 -> 可嵌入 Teradata SQL 的 LATIN 字面量（服务端转回 GBK 字节）。

    参数
    ----
    text : str
        正确的中文（如公司名、'0未逾期' 等 SQL 过滤值）。
    errors : str
        "strict"：GBK 无法编码的字符抛 UnicodeEncodeError（默认）；
        "replace"：无法编码的字符替换为 '?'。

    返回
    ----
    str : 编码后的字面量内容（嵌入 SQL 单引号内即可）。
    """
    if not text:
        return text
    try:
        raw = text.encode("gbk", errors=errors)
    except UnicodeEncodeError:
        raise
    out = []
    for b in raw:
        out.append(chr(TDBYTE_TO_UNICODE.get(b, b)))
    return "".join(out)


class TDLatinCoder:
    """面向对象的编解码器封装（功能与模块级函数一致）。"""

    def decode(self, text, errors="replace"):
        return decode_td_latin(text, errors)

    def encode(self, text, errors="strict"):
        return encode_td_latin(text, errors)
