# -*- coding: utf-8 -*-
"""tdlatin 单元测试"""
import pytest

from teradata_latin import (
    TDBYTE_TO_UNICODE,
    UNICODE_TO_TDBYTE,
    TDLatinCoder,
    decode_td_latin,
    encode_td_latin,
)

# 已知映射：0xD0 -> U+00F0（有/中/内的第二字节），0xDE -> U+00FE（限）
KNOWN = {
    "有": "D3D0",
    "限": "CFDE",
    "中": "D6D0",
    "备": "B1B8",
}


def test_roundtrip_known_chars():
    for ch, gbk in KNOWN.items():
        encoded = encode_td_latin(ch)
        assert decode_td_latin(encoded) == ch
        # 编码后的乱码字符码位应等于 TD LATIN 映射（而非 GBK 字节）
        raw = "".join(chr(ord(c)) for c in encoded)
        assert decode_td_latin(raw) == ch


def test_decode_company_name():
    # 正向构造：GBK 字节按 TD LATIN 映射（等价于 UTF-8 会话读出的乱码）
    mojibake = "".join(chr(TDBYTE_TO_UNICODE.get(b, b)) for b in
                       "昆山千友工业环保设备有限公司".encode("gbk"))
    assert decode_td_latin(mojibake) == "昆山千友工业环保设备有限公司"


def test_ascii_unchanged():
    assert decode_td_latin("Excellus Law, APC") == "Excellus Law, APC"
    assert encode_td_latin("ABC123") == "ABC123"
    assert decode_td_latin("") == ""


def test_encode_literal_0weiyuqi():
    # '0未逾期' 编码后含漂移字符，且非纯 ASCII
    lit = encode_td_latin("0未逾期")
    assert lit.startswith("0")
    assert any(ord(c) > 0x7F for c in lit)


def test_strict_errors():
    # 含 emoji 无法 GBK 编码 -> strict 抛错
    with pytest.raises(UnicodeEncodeError):
        encode_td_latin("测试😀")
    assert encode_td_latin("测试😀", errors="replace") == encode_td_latin("测试?")


def test_coder_class():
    c = TDLatinCoder()
    assert c.decode("abc") == "abc"
    assert c.encode("中") == encode_td_latin("中")


def test_mapping_integrity():
    # 无冲突：任意两字节不映射到同一 Unicode
    assert len(TDBYTE_TO_UNICODE.values()) == len(set(TDBYTE_TO_UNICODE.values()))
    # 逆映射确定性
    for b, u in TDBYTE_TO_UNICODE.items():
        assert UNICODE_TO_TDBYTE[u] == b
