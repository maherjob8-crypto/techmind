from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import sqlite3
import os
from datetime import datetime
import pytz

app = FastAPI(title="Techmind API")

# ضبط توقيت سوريا
SYRIA_TZ = pytz.timezone('Asia/Damascus')

class LoginRequest(BaseModel):
    username: str
    password: str

def init_db():
    # الاتصال بقاعدة البيانات (سيتم إنشاء الملف تلقائياً إذا لم يكن موجوداً)
    conn = sqlite3.connect('techmind.db')
    cursor = conn.cursor()

    # 1. إنشاء جدول المستخدمين
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            name TEXT NOT NULL
        )
    ''')

    # 2. إنشاء جدول تسجيل الحضور (سيفيدنا لاحقاً)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            checkin_time DATETIME,
            status TEXT
        )
    ''')

    # التحقق من وجود حساب المدير
    cursor.execute("SELECT * FROM users WHERE username='admin@techmind.org'")
    if not cursor.fetchone():
        # إضافة حساب المدير (بكلمة مرور معقدة)
        cursor.execute(
            "INSERT INTO users (username, password, role, name) VALUES (?, ?, ?, ?)",
            ('admin@techmind.org', 'T3chM!nd_Adm1n@2026', 'admin', 'المدير العام')
        )
        
        # إضافة حساب الموارد البشرية (باسم الملف الذي حددته hr_manger.html)
        cursor.execute(
            "INSERT INTO users (username, password, role, name) VALUES (?, ?, ?, ?)",
            ('hr', 'Hr_Techmind#2026', 'hr', 'مدير الموارد البشرية')
        )
        
        # إضافة حساب موظف للتجربة
        cursor.execute(
            "INSERT INTO users (username, password, role, name) VALUES (?, ?, ?, ?)",
            ('emp_1', 'Emp123456!', 'employee', 'أحمد سعيد')
        )
        
    conn.commit()
    conn.close()

# تشغيل التهيئة عند بدء السيرفر
init_db()

@app.get("/", response_class=HTMLResponse)
def read_root():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return HTMLResponse("<h1>ملف index.html غير موجود في المجلد!</h1>", status_code=404)

@app.get("/{filename}", response_class=HTMLResponse)
def read_html_files(filename: str):
    # نتحقق من أن الملف المطلوب موجود وينتهي بـ .html لمنع الوصول لملفات أخرى
    if filename.endswith(".html") and os.path.exists(filename):
        return FileResponse(filename)
    raise HTTPException(status_code=404, detail="الصفحة المطلوبة غير موجودة")

@app.post("/api/login")
def login(req: LoginRequest):
    conn = sqlite3.connect('techmind.db')
    cursor = conn.cursor()
    
    # البحث عن المستخدم بكلمة المرور واسم المستخدم
    cursor.execute("SELECT role, name FROM users WHERE username=? AND password=?", (req.username, req.password))
    user = cursor.fetchone()
    conn.close()

    if user:
        role, name = user
        redirect_url = ""
        
        # توجيه كل مستخدم للوحته الخاصة
        if role == "admin":
            redirect_url = "techmind_admin_dashboard.html"
        elif role == "hr":
            # تم استخدام اسم ملفك الخاص بالـ HR هنا
            redirect_url = "hr_manger.html" 
        elif role == "employee":
            redirect_url = "techmind_employee_dashboard.html"
            
        return {
            "status": "success", 
            "role": role, 
            "name": name, 
            "redirect": redirect_url
        }
    else:
        # في حال كانت البيانات خاطئة
        return {"status": "error", "detail": "بيانات الدخول غير صحيحة أو الحساب غير موجود"}

if __name__ == "__main__":
    import uvicorn
    # تشغيل السيرفر على جميع الواجهات (0.0.0.0) ليتمكن الموظفون من الدخول إليه
    uvicorn.run(app, host="0.0.0.0", port=8000)