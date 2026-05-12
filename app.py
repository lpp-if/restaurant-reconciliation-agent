import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from main import RestaurantAgent


@st.cache_resource
def get_agent():
    agent = RestaurantAgent()
    agent.load_all()
    return agent


st.set_page_config(page_title="餐饮对账AI智能Agent", page_icon="🍽️", layout="wide")

st.title("🍽️ 餐饮对账AI智能Agent")
st.markdown("智能对账助手 — 自动识别平台、智能对账、异常预警、自然语言问答")

agent = get_agent()

tab1, tab2, tab3, tab4 = st.tabs(["📊 数据导入", "💬 智能问答", "📋 报表导出", "📖 使用说明"])

with tab1:
    st.subheader("上传账单文件")
    uploaded = st.file_uploader(
        "选择Excel文件（支持任意文件名，自动识别平台）",
        type=["xlsx", "xls"],
        accept_multiple_files=True
    )

    if uploaded:
        for f in uploaded:
            path = os.path.join(agent.sample_dir, f.name)
            with open(path, "wb") as out:
                out.write(f.read())
            agent.load_file(path)
            st.success(f"✅ {f.name} 已加载")

        st.subheader("对账报告")
        recon = agent.reconciler.reconcile(agent.all_records)
        st.text(agent.report_gen.reconciliation_report(recon))

        st.subheader("异常预警")
        alerts = agent.anomaly_detector.detect(agent.all_records)
        st.text(agent.report_gen.anomaly_report(alerts))

        st.subheader("今日简报")
        st.text(agent.report_gen.daily_brief(agent.all_records))

with tab2:
    st.subheader("智能问答")
    st.markdown("用大白话问经营数据，支持多轮对话")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("例如：美团扣了多少手续费？"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        response = agent.chat(prompt)
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)

with tab3:
    st.subheader("报表导出")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("导出所有报表", type="primary"):
            agent.export_all()
            st.success(f"报表已导出到：{agent.output_dir}")

    with col2:
        year = st.number_input("年份", value=2026, min_value=2020, max_value=2030, step=1)
        month = st.number_input("月份", value=5, min_value=1, max_value=12, step=1)
        if st.button("生成月报"):
            st.text(agent.report_gen.monthly_report(agent.all_records, int(year), int(month)))

with tab4:
    st.markdown("""
    ## 功能说明

    | 功能 | 说明 |
    |------|------|
    | 智能识别 | 任意文件名，自动识别美团/饿了么/微信/线下 |
    | 自动对账 | 跨平台对账差异分析 |
    | 异常预警 | 退款率飙升、手续费异常、重复订单自动提醒 |
    | 自然语言问答 | 用大白话问经营数据 |
    | 报表导出 | 一键导出汇总表、对账报告、月报 |

    ## 使用步骤

    1. 在「数据导入」页上传账单Excel文件
    2. 系统自动识别平台并生成对账报告
    3. 在「智能问答」页用中文提问
    4. 在「报表导出」页导出报表

    ## 问答示例

    - 美团扣了多少手续费？
    - 哪个平台最赚钱？
    - 有没有异常？
    - 今天赚了多少？
    - 总共有多少单？
    """)
