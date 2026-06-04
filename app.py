import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd

st.set_page_config(page_title="تحدي المونديال 2026", page_icon="⚽", layout="wide")
st.title("🏆 تحدي المونديال - غروب الشباب 🏆")

# 1. دالة حساب النقاط الذكية بناءً على شروطك
def calculate_points(stage, p_s1, p_s2, r_s1, r_s2, p_ot_winner=None, r_ot_winner=None):
    stages_rules = {
        "الدور الأول (المجموعات)": {"exact": 5, "diff": 3, "winner": 2, "draw_exact": 5, "draw_only": 3, "ot": 0},
        "دور الـ 32": {"exact": 6, "diff": 4, "winner": 3, "draw_exact": 6, "draw_only": 4, "ot": 2},
        "دور الـ 16": {"exact": 6, "diff": 4, "winner": 3, "draw_exact": 6, "draw_only": 4, "ot": 2},
        "ربع النهائي": {"exact": 7, "diff": 5, "winner": 4, "draw_exact": 7, "draw_only": 5, "ot": 3},
        "نصف النهائي": {"exact": 8, "diff": 6, "winner": 5, "draw_exact": 8, "draw_only": 6, "ot": 4},
        "النهائي": {"exact": 12, "diff": 10, "winner": 8, "draw_exact": 12, "draw_only": 10, "ot": 6}
    }
    rule = stages_rules[stage]
    
    if p_s1 > p_s2: p_res = "team1"
    elif p_s2 > p_s1: p_res = "team2"
    else: p_res = "draw"
        
    if r_s1 > r_s2: r_res = "team1"
    elif r_s2 > r_s1: r_res = "team2"
    else: r_res = "draw"
        
    p_diff = p_s1 - p_s2
    r_diff = r_s1 - r_s2
    points = 0
    
    if r_res == "draw":
        if p_res == "draw":
            if p_s1 == r_s1 and p_s2 == r_s2: points += rule["draw_exact"]
            else: points += rule["draw_only"]
    else:
        if p_res == r_res:
            if p_s1 == r_s1 and p_s2 == r_s2: points += rule["exact"]
            elif p_diff == r_diff: points += rule["diff"]
            else: points += rule["winner"]
                
    if stage != "الدور الأول (المجموعات)" and r_res == "draw":
        if p_ot_winner and r_ot_winner and p_ot_winner == r_ot_winner:
            points += rule["ot"]
            
    return points

# 2. الاتصال بقاعدة البيانات
conn = st.connection("gsheets", type=GSheetsConnection)

# أسماء الشباب الـ 8 الجدد بالظبط
friends = ["Tony", "Abdalla", "Ghassan", "Hany", "Jamil", "Dany", "Jebran", "Ghayth"]
stages = ["الدور الأول (المجموعات)", "دور الـ 32", "دور الـ 16", "ربع النهائي", "نصف النهائي", "النهائي"]

tab1, tab2 = st.tabs(["📝 تسجيل التوقعات", "📊 لوحة التحكم وجدول الترتيب"])

with tab1:
    st.subheader("ادخل توقعك للمباراة القادمة")
    col1, col2, col3 = st.columns(3)
    with col1:
        user = st.selectbox("من أنت؟", friends, key="user_select")
        stage_select = st.selectbox("الدور الحالي:", stages, key="stage_select")
    with col2:
        t1_name = st.text_input("الفريق الأول:", "المكسيك")
        p_s1 = st.number_input(f"أهداف {t1_name}:", min_value=0, step=1, key="ps1")
    with col3:
        t2_name = st.text_input("الفريق الثاني:", "كندا")
        p_s2 = st.number_input(f"أهداف {t2_name}:", min_value=0, step=1, key="ps2")
        
    p_ot_winner = "لا يوجد"
    if stage_select != "الدور الأول (المجموعات)" and p_s1 == p_s2:
        p_ot_winner = st.selectbox("في حال التمديد/الترجيح، مين رح يتأهل بالنهاية؟", [t1_name, t2_name])

    if st.button("حفظ التوقع 🚀"):
        new_row = pd.DataFrame([{
            "الاسم": user, "الدور": stage_select, "المباراة": f"{t1_name} x {t2_name}",
            "توقع_أهداف_1": p_s1, "توقع_أهداف_2": p_s2, "متأهل_التمديد": p_ot_winner
        }])
        try:
            existing_data = conn.read(worksheet="predictions", ttl=0)
            updated_data = pd.concat([existing_data, new_row], ignore_index=True)
        except:
            updated_data = new_row
        conn.update(worksheet="predictions", data=updated_data)
        st.success(f"تم حفظ توقعك بنجاح يا {user}! 👍")

with tab2:
    st.subheader("⚙️ لوحة الأدمن لادخال النتيجة الحقيقية وحساب النقاط")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        admin_stage = st.selectbox("اختر الدور للمباراة المنتهية:", stages)
    with col_b:
        r_s1 = st.number_input("أهداف الفريق الأول الحقيقية:", min_value=0, step=1)
    with col_c:
        r_s2 = st.number_input("أهداف الفريق الثاني الحقيقية:", min_value=0, step=1)
        
    r_ot_winner = "لا يوجد"
    if admin_stage != "الدور الأول (المجموعات)" and r_s1 == r_s2:
        r_ot_winner = st.text_input("الفائز النهائي بعد التمديد أو الترجيح:")

    if st.button("🔄 تحديث وعرض جدول ترتيب الشباب"):
        try:
            df = conn.read(worksheet="predictions", ttl=0)
            scores = {f: 0 for f in friends}
            
            for index, row in df.iterrows():
                # التحقق إذا كان الاسم موجود في القائمة الحالية لحساب نقاطه
                if row["الاسم"] in scores:
                    pts = calculate_points(
                        row["الدور"], row["توقع_أهداف_1"], row["توقع_أهداف_2"],
                        r_s1, r_s2, row["متأهل_التمديد"], r_ot_winner
                    )
                    scores[row["الاسم"]] += pts
                
            leaderboard = pd.DataFrame(list(scores.items()), columns=["الاسم", "إجمالي النقاط"])
            leaderboard = leaderboard.sort_values(by="إجمالي النقاط", ascending=False).reset_index(drop=True)
            
            st.success("🏆 جدول الترتيب الحالي للشباب 🏆")
            st.table(leaderboard)
        except Exception as e:
            st.error("تأكد من وجود توقعات مسجلة أولاً بالجدول.")
