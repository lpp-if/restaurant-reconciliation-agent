import pandas as pd
from typing import Tuple, List
from src.models.bill import Platform


PLATFORM_KEYWORDS = {
    Platform.MEITUAN: ["美团", "meituan", "MT"],
    Platform.ELEME: ["饿了么", "eleme", "EM"],
    Platform.WECHAT: ["微信", "wechat", "小程序", "WC"],
    Platform.OFFLINE: ["线下", "收银", "offline", "银豹", "哗啦啦", "OFF"],
}

COLUMN_MAPPING = {
    "order_id": ["订单号", "订单编号", "交易单号", "流水号", "单号"],
    "transaction_time": ["交易时间", "下单时间", "支付时间", "结账时间", "时间"],
    "actual_amount": ["实付金额", "用户实付", "支付金额", "结账金额", "金额", "应收"],
    "discount_amount": ["优惠金额", "平台优惠", "商家优惠", "折扣", "优惠"],
    "refund_amount": ["退款金额", "退款", "退单金额"],
    "commission": ["佣金", "平台佣金", "技术服务费", "服务费", "手续费", "扣点"],
}


def detect_platform(file_path: str, df: pd.DataFrame = None) -> Platform:
    filename = file_path.lower()
    for platform, keywords in PLATFORM_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in filename:
                return platform

    if df is not None:
        text = " ".join(str(col) for col in df.columns)
        for platform, keywords in PLATFORM_KEYWORDS.items():
            for kw in keywords:
                if kw in text:
                    return platform

    return Platform.UNKNOWN


def map_columns(df: pd.DataFrame) -> dict:
    mapped = {}
    for field, candidates in COLUMN_MAPPING.items():
        for col in df.columns:
            col_clean = str(col).strip()
            if col_clean in candidates:
                mapped[field] = col
                break
    return mapped


def detect_file(file_path: str) -> Tuple[Platform, pd.DataFrame, dict]:
    df = pd.read_excel(file_path, engine="openpyxl")
    platform = detect_platform(file_path, df)
    column_map = map_columns(df)
    return platform, df, column_map
