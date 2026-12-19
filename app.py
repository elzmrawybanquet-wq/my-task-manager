import streamlit as st
from google import genai
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import uuid

st.set_page_config(
    page_title="مدير مهام حفلات جولدن جويل",
    page_icon="🏨",
    layout="wide"
)

# تنسيق عربي مريح للموبايل
st.markdown("""
<style>
    .stApp { direction: rtl; text-align: right; }
    h1, h2, h3, p, label, div, button, select, textarea, input {
        direction: rtl;
        text-align: right;
    }
    .stButton > button { width: 100%; }
</style>
""", unsafe_allow_html=True)

# --- دستور العمل وفريق فندق جولدن جويل ---
SYSTEM_PROMPT = """
أنت مساعد عمليات ميدانية وخبير إدارة حفلات ومؤتمرات في فندق "جولدن جويل" (Golden Jewel Hotel).
مهمتك إعداد خطط تشغيلية وتاسكات ميدانية دقيقة، مباشرة، وقابلة للتنفيذ الفوري وموزعة بالأسماء والتوقيتات.

هيكل الفريق الميداني المعتمد:
1. محمود سعيد (مشرف / رئيس صف): الإشراف الميداني، متابعة التنفيذ، استلام المواقع.
2. يارا أحمد (Banquet Coordinator): التنسيق التشغيلي، متابعة الجداول، التواصل مع الأقسام.
3. أميرة أحمد (Sales Banquet): التأكد من بنود العقد، التوقيعات، التأمين المالي، ومتطلبات العميل.
4. علي أحمد (مضيف): الضيافة، الاستقبال، تجهيز السيرفيس.
5. علي محمود (كاجوال ثابت): الدعم اللوجستي، التجهيز، النقل، والتشطيبات.

المقاول الخارجي المعتمد للديكور:
- شركة برايدال (Bridal).

قواعد التشغيل الأساسية والتايم لاين:
1. نموذج المرور الدوري: الالتزام ببنود نموذج المرور الدوري (SF 08-13-19).
2. أفراح الشاطئ وحمام السباحة: التجهيز يتم على مرحلتين، والتسليم النهائي للموقع يكون قبل الحفل بساعة كاملة.
3. المؤتمرات: تطبيق قواعد تنظيم المؤتمرات وتأمين الهدايا والمواد الدعائية.
4. ساعة الصفر المعتادة للحفلات: تبدأ 8:00 مساءً، والتسليم/الإخلاء 2:00 صباحاً مع تفعيل بند التأمين المالي.

اكتب الخطة دائماً في شكل نقاط واضحة وتايم لاين زمني مع تحديد (المسؤول بالاسم) أمام كل مهمة، وأضف قائمة تحقق (Checklist) سريعة للاستلام والتسليم.
"""

# --- الاتصال بـ Google Sheets ---
@st.cache_resource
def get_worksheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=scopes,
    )
    client = gspread.authorize(creds)
    sheet = client.open_by_url(st.secrets["SHEET_URL"])
    return sheet.sheet1

def load_tasks():
    ws = get_worksheet()
    records = ws.get_all_records()
    return records

def save_task(event_date, event_type, location, guests, status, plan_text):
    ws = get_worksheet()
    task_id = f"GJ-{str(uuid.uuid4())[:6].upper()}"
    row = [task_id, str(event_date), event_type, location, str(guests), status, plan_text]
    ws.append_row(row)
    return task_id

def update_task_status(task_id, new_status):
    ws = get_worksheet()
    cell = ws.find(task_id, in_column=1)
    if cell:
        ws.update_cell(cell.row, 6, new_status)
        return True
    return False

def delete_task(task_id):
    ws = get_worksheet()
    cell = ws.find(task_id, in_column=1)
    if cell:
        ws.delete_rows(cell.row)
        return True
    return False

# --- الاتصال بـ Gemini ---
def generate_plan(prompt_text):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"{SYSTEM_PROMPT}\n\nتفاصيل الفعالية المطلوبة:\n{prompt_text}"
    )
    return response.text

# --- واجهة التطبيق ---
st.title("🏨 نظام إدارة مهام حفلات جولدن جويل")

tab_new, tab_archive = st.tabs(["➕ إنشاء تاسك / خطة جديدة", "🗂️ أرشيف المهام والتبديل بينها"])

# التبويب الأول: إنشاء مهمة جديدة
with tab_new:
    st.subheader("توليد وحفظ خطة تشغيلية جديدة")
    col1, col2 = st.columns(2)
    with col1:
        event_date = st.date_input("تاريخ الفعالية", value=datetime.today())
        event_type = st.selectbox(
            "نوع الفعالية",
            ["فرح (قاعة)", "فرح (شاطئ / حمام سباحة)", "مؤتمر", "مرور دوري (SF 08-13-19)", "فعالية خاصة"]
        )
    with col2:
        location = st.text_input("المكان / القاعة", placeholder="مثال: قاعة دايموند / الشاطئ / حمام السباحة")
        guests = st.number_input("عدد الضيوف", min_value=0, value=150, step=10)

    extra_notes = st.text_area(
        "ملاحظات إضافية أو تعليمات خاصة (ديكور برايدال، هدايا، توقيت مختلف...)",
        height=120,
        placeholder="اكتب أي تفاصيل إضافية هنا..."
    )

    if st.button("🚀 توليد الخطة وحفظها في Google Sheets", type="primary"):
        if not location.strip():
            st.warning("من فضلك اكتب اسم المكان أو القاعة أولاً.")
        else:
            with st.spinner("جاري إعداد الخطة وحفظها في الأرشيف..."):
                try:
                    prompt = (
                        f"التاريخ: {event_date}\n"
                        f"نوع الفعالية: {event_type}\n"
                        f"المكان: {location}\n"
                        f"عدد الضيوف: {guests}\n"
                        f"ملاحظات إضافية: {extra_notes if extra_notes.strip() else 'لا توجد'}"
                    )
                    plan_text = generate_plan(prompt)
                    task_id = save_task(
                        event_date=event_date,
                        event_type=event_type,
                        location=location,
                        guests=guests,
                        status="قيد التنفيذ",
                        plan_text=plan_text
                    )
                    st.success(f"تم توليد الخطة وحفظها في Google Sheets برقم: {task_id}")
                    st.markdown("---")
                    st.markdown(plan_text)
                except Exception as e:
                    st.error(f"حدث خطأ أثناء التنفيذ أو الحفظ: {e}")

# التبويب الثاني: الأرشيف والتبديل بين التاسكات
with tab_archive:
    st.subheader("أرشيف المهام المحفوظة (مرتبط بـ Google Sheets)")
    if st.button("🔄 تحديث القائمة من Google Sheets"):
        st.rerun()

    try:
        tasks = load_tasks()
        if not tasks:
            st.info("لا توجد مهام محفوظة في الجدول حتى الآن. ابدأ بإنشاء أول مهمة من التبويب الأول.")
        else:
            # عرض الأحدث أولاً
            tasks_rev = list(reversed(tasks))
            options = {
                f"{t.get('id', '')} | {t.get('نوع الفعالية', '')} - {t.get('المكان', '')} | {t.get('التاريخ', '')} [{t.get('الحالة', '')}]": t
                for t in tasks_rev
            }
            selected_label = st.selectbox("اختر التاسك لعرضه والتبديل إليه:", list(options.keys()))
            selected_task = options[selected_label]
            t_id = str(selected_task.get("id", ""))

            st.markdown("---")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("رقم المهمة", t_id)
            c2.metric("التاريخ", str(selected_task.get("التاريخ", "")))
            c3.metric("عدد الضيوف", str(selected_task.get("عدد الضيوف", "")))
            c4.metric("الحالة الحالية", str(selected_task.get("الحالة", "")))

            col_s1, col_s2 = st.columns(2)
            with col_s1:
                new_status = st.selectbox(
                    "تغيير الحالة:",
                    ["قيد التنفيذ", "تم التسليم للمقاول", "مكتمل", "ملغي"],
                    index=0
                )
                if st.button("💾 حفظ الحالة الجديدة"):
                    if update_task_status(t_id, new_status):
                        st.success("تم تحديث الحالة في Google Sheets!")
                        st.rerun()
            with col_s2:
                st.write("")
                st.write("")
                if st.button("🗑️ حذف هذا التاسك من الأرشيف"):
                    if delete_task(t_id):
                        st.success("تم حذف التاسك بنجاح.")
                        st.rerun()

            st.markdown("### 📋 تفاصيل الخطة التشغيلية")
            st.markdown(selected_task.get("الخطة الكاملة", ""))
    except Exception as e:
        st.error(f"تعذر قراءة البيانات من Google Sheets: {e}")
