import webview
import os
import sys

def get_base_path():
    """الحصول على مسار الملفات سواء كان التشغيل عادياً أو بعد التغليف"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def main():
    base_path = get_base_path()
    html_path = os.path.join(base_path, 'index.html')

    # التحقق من وجود الملف
    if not os.path.exists(html_path):
        print(f"Error: index.html not found at {html_path}")
        return

    # إنشاء النافذة في وضع ملء الشاشة (Fullscreen)
    # هذا هو الحل الجذري لمشكلة عدم ظهور المؤقت في المنتصف
    webview.create_window(
        title='FOX CLOCK',
        url=html_path,
        fullscreen=True,      # يفتح التطبيق على كامل الشاشة
        resizable=True,       # يسمح بتغيير الحجم (اختياري)
        text_select=False     # يمنع تحديد النصوص (اختياري)
    )

    # بدء حلقة العرض
    webview.start()

if __name__ == '__main__':
    main()