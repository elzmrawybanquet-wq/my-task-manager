import streamlit as st
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process

# تحميل مفتاح الـ API وإعدادات الموديل من ملف .env
load_dotenv()

# إعداد صفحة الواجهة
st.set_page_config(page_title="مدير المهام الذكي", page_icon="📋", layout="wide")

st.markdown("""
<style>
    .main { direction: rtl; text-align: right; }
    textarea, input, .stMarkdown { direction: rtl; text-align: right; }
</style>
""", unsafe_allow_html=True)

st.title("📋 نظام إدارة المهام وتتبع الموظفين (CrewAI)")
st.write("أدخل بيانات فريق العمل والمهام المطلوبة، وسيقوم الوكيل الذكي بتوزيعها وتحديد المواعيد النهائية وخطة المتابعة.")

col1, col2 = st.columns(2)

with col1:
    employees_input = st.text_area(
        "👥 قائمة الموظفين وتخصصاتهم:",
        height=200,
        value="- أحمد: مطور برمجيات Backend (سريع في قواعد البيانات والـ API)\n- سارة: مصممة واجهات UI/UX (دقيقة في التصميم وتجربة المستخدم)\n- محمود: مسؤول اختبار الجودة وكتابة التقارير"
    )

with col2:
    tasks_input = st.text_area(
        "📝 قائمة المهام المطلوبة:",
        height=200,
        value="- تصميم شاشة تسجيل الدخول ولوحة التحكم الرئيسية\n- بناء قاعدة بيانات المستخدمين وربطها بالسيرفر\n- اختبار النظام بالكامل وتجهيز تقرير الأخطاء قبل نهاية الأسبوع"
    )

notes_input = st.text_input(
    "⏱️ ملاحظات إضافية أو مواعيد محددة (اختياري):",
    value="يجب تسليم كافة المهام خلال 4 أيام عمل مع متابعة يومية."
)

if st.button("🚀 توزيع المهام وإنشاء خطة المتابعة", type="primary"):
    if not employees_input.strip() or not tasks_input.strip():
        st.warning("يرجى إدخال بيانات الموظفين والمهام أولاً.")
    else:
        with st.spinner("جاري تحليل المهارات وتوزيع المهام بواسطة الوكيل الذكي..."):
            # تعريف الوكيل منسق المهام
            coordinator = Agent(
                role="Task Coordinator",
                goal="Assign tasks to employees based on their skills and create a clear daily tracking plan",
                backstory="Experienced project manager skilled in organizing workflows and matching tasks to the right team members.",
                llm="gemini/gemini-3.5-flash-lite",
                verbose=False,
                allow_delegation=False
            )

            # تعريف المهمة بناءً على مدخلاتك من الواجهة
            assignment_task = Task(
                description=f"""
                قم بمراجعة قائمة الموظفين التالية وتخصصاتهم:
                {employees_input}

                وقم بتوزيع المهام التالية عليهم بأفضل شكل ممكن:
                {tasks_input}

                مع مراعاة هذه الملاحظات:
                {notes_input}

                اكتب التقرير باللغة العربية بشكل منظم يشمل:
                1. جدول توزيع المهام (اسم الموظف، المهمة المسندة، سبب الاختيار، الموعد النهائي).
                2. خطة المتابعة اليومية لكل موظف لضمان التسليم في الوقت المحدد.
                """,
                expected_output="تقرير عربي منظم يتضمن جدول توزيع المهام وخطة المتابعة اليومية لكل موظف.",
                agent=coordinator
            )

            # تشغيل الطاقم
            crew = Crew(
                agents=[coordinator],
                tasks=[assignment_task],
                process=Process.sequential,
                verbose=False
            )

            result = crew.kickoff()

        st.success("✅ تم إعداد خطة التوزيع والمتابعة بنجاح!")
        st.markdown("---")
        st.markdown(result.raw)