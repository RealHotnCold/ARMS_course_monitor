import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram import Update
import threading
import time
import json
import threading

TOKEN = "8772028910:AAGdZU_P3yT72ZTkBlPkC5cQzp8RhC3QYFc"
CHAT_ID = "2103276083"

USERNAME = "192511036"
PASSWORD = "Lawren_10"
FILE = "courses.json"
#course list
def load_courses():
    try:
        with open(FILE) as f:
            return json.load(f)
    except:
        return []

def save_courses(courses):
    with open(FILE, "w") as f:
        json.dump(courses, f)
#Login

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def create_driver():
    options = Options()

    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    # Important for cloud
    options.binary_location = "/usr/bin/chromium"

    driver = webdriver.Chrome(options=options)
    return driver
driver = create_driver()
driver.get("https://arms.sse.saveetha.com/")
driver.find_element(By.ID, "txtusername").send_keys(USERNAME)
driver.find_element(By.ID, "txtpassword").send_keys(PASSWORD)
driver.find_element(By.ID, "btnlogin").click()

time.sleep(5)
#Directly move to a hidden page
driver.get("https://arms.sse.saveetha.com/StudentPortal/SlotSelect.aspx")

time.sleep(5)

def enroll_course(driver, course_code):
    labels = driver.find_elements(By.XPATH, "//label")

    for label in labels:
        if course_code in label.text:
            try:
                radio = label.find_element(By.XPATH, ".//input[@type='radio']")
                
                # Click radio
                driver.execute_script("arguments[0].click();", radio)
                print("Selected:", course_code)

                time.sleep(1)

                # Click send for approval
                driver.find_element(By.XPATH, "//button[contains(text(),'Send')]").click()
                time.sleep(2)

                # Click yes
                driver.find_element(By.XPATH, "//button[contains(text(),'Yes')]").click()

                print("Enrollment attempted!")
                return True

            except:
                print("Course found but not selectable")
                return False

    print("Course not found")
    return False

def check_availability(driver, course_code):
    labels = driver.find_elements(By.XPATH, "//label")

    for label in labels:
        if course_code in label.text:
            text = label.text

            # Extract slot count (last number in text)
            import re
            match = re.search(r'\b\d+\b$', text)

            slots = int(match.group()) if match else 0

            # Check if radio exists (selectable)
            try:
                label.find_element(By.XPATH, ".//input[@type='radio']")
                selectable = True
            except:
                selectable = False

            return slots, selectable

    return 0, False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ Bot started!\nUse /add <course_code>")

    thread = threading.Thread(target=monitor, args=(context.application,))
    thread.daemon = True
    thread.start()

async def add_course(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /add UBA5325")
        return

    course = context.args[0].upper()
    courses = load_courses()

    if course not in courses:
        courses.append(course)
        save_courses(courses)
        await update.message.reply_text(f"✅ Added {course}")
    else:
        await update.message.reply_text("Already tracking")

async def remove_course(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /remove UBA5325")
        return

    course = context.args[0].upper()
    courses = load_courses()

    if course in courses:
        courses.remove(course)
        save_courses(courses)
        await update.message.reply_text(f"❌ Removed {course}")
    else:
        await update.message.reply_text("Not found")

async def list_courses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    courses = load_courses()

    if not courses:
        await update.message.reply_text("No courses tracked")
    else:
        await update.message.reply_text("\n".join(courses))

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("pong")

def monitor(app):
    from selenium import webdriver

    driver = webdriver.Chrome()
    login(driver)
    driver.get("https://arms.sse.saveetha.com/StudentPortal/SlotSelect.aspx")

    global monitor_running, last_status

    if "Login" in driver.title:
        print("Session expired, logging in again...")
        login(driver)
        driver.get("https://arms.sse.saveetha.com/StudentPortal/SlotSelect.aspx")
        
    while monitor_running:
        try:
            courses = load_courses()

            for course in courses:
                slots, selectable = check_availability(driver, course)

                prev = last_status.get(course, (0, False))

                # 🔔 Notify on change
                if (slots > 0 or selectable) and not (prev[0] > 0 or prev[1]):
                    app.bot.send_message(
                        chat_id=CHAT_ID,
                        text=f"🚨 {course} AVAILABLE!\nSlots: {slots}"
                    )

                # ⚡ Optional auto-enroll
                if selectable:
                    success = enroll_course(driver, course)
                    if success:
                        app.bot.send_message(
                            chat_id=CHAT_ID,
                            text=f"✅ Enrolled in {course}"
                        )

                last_status[course] = (slots, selectable)

        except Exception as e:
            print("Error:", e)

        try:
            driver.refresh()
        except:
            driver.get("https://arms.sse.saveetha.com/StudentPortal/SlotSelect.aspx")
        time.sleep(10)

    driver.quit()

monitor_thread = None

async def run(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global monitor_thread

    if monitor_thread and monitor_thread.is_alive():
        await update.message.reply_text("⚠️ Already running")
        return

    monitor_thread = threading.Thread(target=monitor, args=(context.application,))
    monitor_thread.daemon = True
    monitor_thread.start()

    await update.message.reply_text("🚀 Monitoring started")

monitor_thread = None
monitor_running = False
last_status = {}

async def monitor_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from selenium import webdriver

    await update.message.reply_text("🔍 Checking courses...")

    driver = webdriver.Chrome()
    login(driver)
    driver.get("https://arms.sse.saveetha.com/StudentPortal/SlotSelect.aspx")

    courses = load_courses()

    results = []

    for course in courses:
        slots, selectable = check_availability(driver, course)

        status = f"{course} → Slots: {slots}"
        if selectable:
            status += " ✅ Selectable"

        results.append(status)

    driver.quit()

    await update.message.reply_text("\n".join(results))
async def watch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global monitor_thread, monitor_running

    if monitor_running:
        await update.message.reply_text("⚠️ Already monitoring")
        return

    monitor_running = True

    monitor_thread = threading.Thread(
        target=monitor,
        args=(context.application,)
    )
    monitor_thread.daemon = True
    monitor_thread.start()

    await update.message.reply_text("👀 Started monitoring courses")

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global monitor_running

    monitor_running = False
    await update.message.reply_text("🛑 Monitoring stopped")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    courses = load_courses()

    msg = f"🤖 Bot running: {monitor_running}\n\n"

    if not courses:
        msg += "No courses tracked"
    else:
        for c in courses:
            slots, selectable = last_status.get(c, (0, False))
            msg += f"{c} → Slots: {slots}\n"

    await update.message.reply_text(msg)

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("add", add_course))
app.add_handler(CommandHandler("remove", remove_course))
app.add_handler(CommandHandler("list", list_courses))
app.add_handler(CommandHandler("ping", ping))
app.add_handler(CommandHandler("run", run))
app.add_handler(CommandHandler("monitor", monitor_now))
app.add_handler(CommandHandler("watch", watch))
app.add_handler(CommandHandler("stop", stop))
app.add_handler(CommandHandler("status", status))

app.run_polling()
