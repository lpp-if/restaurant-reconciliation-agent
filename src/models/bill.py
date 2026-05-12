from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Platform(Enum):
    MEITUAN = "美团"
    ELEME = "饿了么"
    WECHAT = "微信小程序"
    OFFLINE = "线下收银"
    UNKNOWN = "未知"


@dataclass
class BillRecord:
    order_id: str
    platform: Platform
    transaction_time: datetime
    actual_amount: float
    discount_amount: float = 0.0
    refund_amount: float = 0.0
    commission: float = 0.0
    actual_payout: float = 0.0
    status: str = "正常"

    def __post_init__(self):
        if self.actual_payout == 0.0:
            self.actual_payout = (
                self.actual_amount - self.commission - self.refund_amount
            )
