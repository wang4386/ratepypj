import streamlit as st
import pandas as pd
import os
from datetime import datetime

# ================= 配置区域 =================
# 在这里替换你的真实名单
MEMBER_LIST = [
    "张三", "李四", "王五", "赵六", "钱七", 
    # ... 把你的50个人名放在这里
]

# 评价维度和对应的满分
CRITERIA = {
    "维度1: 工作态度": 20,
    "维度2: 专业能力": 30,
    "维度3: 团队协作": 20,
    "维度4: 创新能力": 30
}

# 管理员密码
ADMIN_PASSWORD = "admin123" 
# ===========================================

DATA_FILE = "ratings_data.csv"

def get_submitted_users():
    """读取已提交打分的人员名单"""
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            if '打分人' in df.columns:
                return df['打分人'].unique().tolist()
        except:
            return []
    return []

def save_data(rater, ratings):
    """保存评分数据到CSV"""
    df_new = pd.DataFrame(ratings)
    df_new['打分人'] = rater
    df_new['提交时间'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if not os.path.exists(DATA_FILE):
        df_new.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
    else:
        df_new.to_csv(DATA_FILE, mode='a', header=False, index=False, encoding='utf-8-sig')

def main():
    st.set_page_config(page_title="年度互评打分", layout="centered")
    st.title("📋 团队成员互评问卷")

    # 获取已提交名单（用于逻辑判断，但默认不显示）
    submitted_users = get_submitted_users()

    # ------------------ 侧边栏：管理员后台 ------------------
    with st.sidebar:
        st.header("管理员后台")
        
        # 只有输入密码后，才会展开显示进度和名单
        admin_pwd = st.text_input("输入密码查看进度与结果", type="password")
        
        if admin_pwd == ADMIN_PASSWORD:
            st.success("🔓 管理员身份已验证")
            
            # 1. 显示进度
            st.write(f"📊 **目前进度**: {len(submitted_users)} / {len(MEMBER_LIST)}")
            progress = len(submitted_users) / len(MEMBER_LIST)
            st.progress(progress)
            
            # 2. 显示未提交人员
            not_submitted = [m for m in MEMBER_LIST if m not in submitted_users]
            if len(not_submitted) > 0:
                with st.expander("查看未提交人员名单"):
                    st.write(not_submitted)
            else:
                st.success("所有人都已完成提交！")

            st.divider()
            
            # 3. 数据导出功能
            if os.path.exists(DATA_FILE):
                df = pd.read_csv(DATA_FILE)
                
                if st.button("计算并导出最终结果"):
                    numeric_cols = list(CRITERIA.keys())
                    # 按被评分人分组计算平均分
                    summary = df.groupby('被评分人')[numeric_cols].mean().reset_index()
                    # 计算总分
                    summary['总分'] = summary[numeric_cols].sum(axis=1)
                    # 排序
                    summary = summary.sort_values(by='总分', ascending=False)
                    # 格式化保留2位小数
                    summary = summary.round(2)
                    
                    excel_file = "Final_Results.xlsx"
                    summary.to_excel(excel_file, index=False)
                    
                    st.success("计算完成！")
                    with open(excel_file, "rb") as f:
                        st.download_button("📥 下载平均分Excel", f, file_name="最终平均分.xlsx")
            else:
                st.info("暂无数据可导出")
        
        elif admin_pwd:
            st.error("密码错误")

    # ------------------ 主界面：用户打分区域 ------------------
    
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        st.info("请在下方选择你的名字开始打分")
        
        current_user = st.selectbox("我是...", ["请选择"] + MEMBER_LIST)
        
        if current_user != "请选择":
            # 检查是否重复提交
            if current_user in submitted_users:
                st.error(f"⛔ {current_user}，你已经完成过打分，系统已锁定，不可重复提交。")
            else:
                if st.button("开始打分"):
                    st.session_state.user = current_user
                    st.session_state.logged_in = True
                    st.rerun()
    else:
        # 打分正式界面
        user = st.session_state.user
        st.subheader(f"👋 你好，{user}")
        st.caption("请给以下同事打分（默认已设为满分，请滑动调整扣分项）")
        
        targets = [m for m in MEMBER_LIST if m != user]
        ratings_buffer = []
        
        with st.form("rating_form"):
            for target in targets:
                # 默认折叠
                with st.expander(f"给 {target} 打分", expanded=False):
                    c1, c2 = st.columns(2)
                    keys = list(CRITERIA.keys())
                    
                    with c1:
                        # 默认值设为满分
                        s1 = st.slider(f"{keys[0]} (满分{CRITERIA[keys[0]]})", 0, CRITERIA[keys[0]], CRITERIA[keys[0]], key=f"{target}_1")
                        s2 = st.slider(f"{keys[1]} (满分{CRITERIA[keys[1]]})", 0, CRITERIA[keys[1]], CRITERIA[keys[1]], key=f"{target}_2")
                    with c2:
                        s3 = st.slider(f"{keys[2]} (满分{CRITERIA[keys[2]]})", 0, CRITERIA[keys[2]], CRITERIA[keys[2]], key=f"{target}_3")
                        s4 = st.slider(f"{keys[3]} (满分{CRITERIA[keys[3]]})", 0, CRITERIA[keys[3]], CRITERIA[keys[3]], key=f"{target}_4")
                    
                    ratings_buffer.append({
                        "被评分人": target,
                        keys[0]: s1,
                        keys[1]: s2,
                        keys[2]: s3,
                        keys[3]: s4
                    })

            st.warning("⚠️ 提交后将无法修改，请确认无误。")
            submit = st.form_submit_button("提交所有评分")
            
            if submit:
                save_data(user, ratings_buffer)
                st.balloons()
                st.success("✅ 提交成功！感谢你的参与。请直接关闭页面。")
                st.session_state.submitted = True
                st.stop()

if __name__ == "__main__":
    main()