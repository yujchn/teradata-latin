# -*- coding: utf-8 -*-
"""Teradata LATIN 中文编解码组件。

解决 teradatasql（固定 UTF-8 会话）读取 LATIN 列中 GBK 中文的乱码问题：
* decode_td_latin: 读出乱码 -> 正确中文
* encode_td_latin: 正确中文 -> SQL 字面量（服务端 UNICODE_TO_LATIN 还原字节）
"""
from .coder import TDLatinCoder, decode_td_latin, encode_td_latin
from .mapping import DRIFT_BYTE_COUNT, TDBYTE_TO_UNICODE, UNICODE_TO_TDBYTE

__version__ = "0.1.1"
__all__ = [
    "decode_td_latin",
    "encode_td_latin",
    "TDLatinCoder",
    "TDBYTE_TO_UNICODE",
    "UNICODE_TO_TDBYTE",
    "DRIFT_BYTE_COUNT",
]
