import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os


def gen(prefix, n, comm_range, fee_name):
    np.random.seed(hash(prefix) % 2**31)
    rows = []
    for i in range(n):
        price = np.random.uniform(20, 150)
        disc = np.random.uniform(0, 20) if np.random.random() > 0.7 else 0
        actual = price - disc
        comm = actual * np.random.uniform(*comm_range)
        ref = actual if np.random.random() > 0.95 else 0
        rows.append({
            "订单号": f"{prefix}{datetime.now().year}{i+1:06d}",
            "交易时间": datetime.now() - timedelta(days=np.random.randint(0, 30), hours=np.random.randint(0, 24)),
            "实付金额": round(actual, 2),
            "优惠金额": round(disc, 2),
            "退款金额": round(ref, 2),
            fee_name: round(comm, 2),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    d = os.path.join(os.path.dirname(__file__), "data", "sample")
    os.makedirs(d, exist_ok=True)
    gen("MT", 200, (0.15, 0.22), "平台佣金").to_excel(os.path.join(d, "美团账单.xlsx"), index=False)
    gen("EM", 150, (0.12, 0.20), "服务费").to_excel(os.path.join(d, "饿了么账单.xlsx"), index=False)
    gen("WC", 100, (0.005, 0.008), "手续费").to_excel(os.path.join(d, "微信小程序.xlsx"), index=False)
    gen("OFF", 80, (0, 0.01), "手续费").to_excel(os.path.join(d, "线下收银.xlsx"), index=False)
    print("示例数据已生成到 data/sample/")
