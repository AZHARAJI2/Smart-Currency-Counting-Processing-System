"""
نظام عد النقد الذكي - نسخة سريعة جداً
✅ سرعة فائقة: 10ms - 2000ms
✅ العملة: ريال يمني
"""

import sys
import json
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QDialog,
    QListWidget, QListWidgetItem, QMessageBox, QFrame,
    QInputDialog, QLineEdit, QSlider, QCheckBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt5.QtGui import QFont
import paho.mqtt.client as mqtt
import sqlite3
from datetime import datetime
import tempfile

# ✅ مكتبات النطق الصوتي
from gtts import gTTS

# ============================================
#   إعدادات البرنامج
# ============================================
SETTINGS_FILE = "settings.json"
DEFAULT_DENOMINATIONS = [20, 50, 100, 200, 250, 500, 1000, 5000, 10000]  # ✅ فئات الريال اليمني

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "denominations": data.get("denominations", DEFAULT_DENOMINATIONS),
                    "counting_speed": data.get("counting_speed", 200),  # ✅ سرعة افتراضية أعلى
                    "mqtt_broker": data.get("mqtt_broker", "broker.hivemq.com"),
                    "mqtt_port": data.get("mqtt_port", 1883),
                    "voice_enabled": data.get("voice_enabled", True)
                }
        except:
            pass
    return {
        "denominations": DEFAULT_DENOMINATIONS,
        "counting_speed": 200,
        "mqtt_broker": "broker.hivemq.com",
        "mqtt_port": 1883,
        "voice_enabled": True
    }

def save_settings(denominations, counting_speed=200, mqtt_broker="broker.hivemq.com",
                  mqtt_port=1883, voice_enabled=True):
    data = {
        "denominations": denominations,
        "counting_speed": counting_speed,
        "mqtt_broker": mqtt_broker,
        "mqtt_port": mqtt_port,
        "voice_enabled": voice_enabled
    }
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ============================================
#   نظام التفقيط العربي - ريال يمني
# ============================================
class ArabicNumberConverter:
    """تحويل الأرقام إلى نص عربي (تفقيط) - ريال يمني"""

    def __init__(self):
        self.ones = ['', 'واحد', 'اثنان', 'ثلاثة', 'أربعة', 'خمسة',
                     'ستة', 'سبعة', 'ثمانية', 'تسعة']

        self.tens = ['', '', 'عشرون', 'ثلاثون', 'أربعون', 'خمسون',
                     'ستون', 'سبعون', 'ثمانون', 'تسعون']

        self.teens = ['عشرة', 'أحد عشر', 'اثنا عشر', 'ثلاثة عشر', 'أربعة عشر',
                      'خمسة عشر', 'ستة عشر', 'سبعة عشر', 'ثمانية عشر', 'تسعة عشر']

        self.hundreds = ['', 'مائة', 'مئتان', 'ثلاثمائة', 'أربعمائة', 'خمسمائة',
                         'ستمائة', 'سبعمائة', 'ثمانمائة', 'تسعمائة']

    def convert(self, number):
        """تحويل رقم إلى نص عربي"""
        if number == 0:
            return "صفر ريال يمني"

        result = []

        # الملايين
        if number >= 1000000:
            millions = number // 1000000
            if millions == 1:
                result.append("مليون")
            elif millions == 2:
                result.append("مليونان")
            elif millions <= 10:
                result.append(self.ones[millions] + " ملايين")
            else:
                result.append(self.convert(millions).replace(" ريال يمني", "") + " مليون")
            number %= 1000000

        # الآلاف
        if number >= 1000:
            thousands = number // 1000
            if thousands == 1:
                result.append("ألف")
            elif thousands == 2:
                result.append("ألفان")
            elif thousands <= 10:
                result.append(self.ones[thousands] + " آلاف")
            else:
                result.append(self.convert(thousands).replace(" ريال يمني", "") + " ألف")
            number %= 1000

        # المئات
        if number >= 100:
            result.append(self.hundreds[number // 100])
            number %= 100

        # العشرات والآحاد
        if number >= 20:
            if number % 10 != 0:
                result.append(self.ones[number % 10] + " و" + self.tens[number // 10])
            else:
                result.append(self.tens[number // 10])
        elif number >= 10:
            result.append(self.teens[number - 10])
        elif number > 0:
            result.append(self.ones[number])

        return ' و'.join(result) + " ريال يمني"

# ============================================
#   نظام النطق الصوتي - نسخة مستقرة
# ============================================
class ArabicTTS:
    """نظام النطق الصوتي باللغة العربية - نسخة مستقرة"""

    def __init__(self):
        self.temp_dir = tempfile.gettempdir()
        self.audio_method = self._detect_audio_method()

    def _detect_audio_method(self):
        """اكتشاف أفضل طريقة لتشغيل الصوت"""
        try:
            from playsound import playsound
            return "playsound"
        except:
            try:
                import pygame
                return "pygame"
            except:
                return None

    def speak(self, text):
        """نطق النص العربي"""
        if not self.audio_method:
            print("❌ لا توجد مكتبة صوتية مثبتة!")
            return False

        try:
            audio_file = os.path.join(self.temp_dir, "tts_temp.mp3")

            tts = gTTS(text=text, lang='ar', slow=False)
            tts.save(audio_file)

            if self.audio_method == "playsound":
                from playsound import playsound
                playsound(audio_file)
            else:
                import pygame
                pygame.mixer.init()
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
                pygame.mixer.quit()

            try:
                import time
                time.sleep(0.5)
                if os.path.exists(audio_file):
                    os.remove(audio_file)
            except:
                pass

            return True

        except Exception as e:
            print(f"❌ خطأ في النطق: {e}")
            return False

    def speak_confirmation(self, total, tafqeet_text):
        """نطق المبلغ الإجمالي + سؤال التأكيد"""
        text = f"المبلغ الإجمالي {tafqeet_text}. هل تريد تأكيد الإيداع؟"
        return self.speak(text)

# ============================================
#   قاعدة البيانات
# ============================================
class DatabaseManager:
    """إدارة قاعدة بيانات المعاملات"""

    def __init__(self, db_name='currency_transactions.db'):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.setup_database()

    def setup_database(self):
        """إنشاء الجداول"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                count INTEGER,
                denomination INTEGER,
                total_value INTEGER,
                total_text_ar TEXT,
                operator_name TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def save_transaction(self, count, denomination, total_value, total_text, operator_name=""):
        """حفظ معاملة جديدة"""
        self.cursor.execute('''
            INSERT INTO transactions (count, denomination, total_value, total_text_ar, operator_name)
            VALUES (?, ?, ?, ?, ?)
        ''', (count, denomination, total_value, total_text, operator_name))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_transactions(self, limit=10):
        """استرجاع آخر المعاملات"""
        self.cursor.execute('''
            SELECT * FROM transactions 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
        return self.cursor.fetchall()

# ============================================
#   الـ MQTT Thread
# ============================================
class MQTTThread(QThread):
    count_received = pyqtSignal(int)
    status_signal = pyqtSignal(str)
    connection_status = pyqtSignal(bool)

    def __init__(self, mqtt_broker="broker.hivemq.com", mqtt_port=1883):
        super().__init__()
        self.broker = mqtt_broker
        self.port = mqtt_port
        self.running = False
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.status_signal.emit("متصل بخادم MQTT")
            self.connection_status.emit(True)
            client.subscribe("bank/currency/count")
        else:
            self.status_signal.emit(f"خطأ في الاتصال: {rc}")
            self.connection_status.emit(False)

    def on_disconnect(self, client, userdata, rc):
        self.status_signal.emit("انقطع الاتصال")
        self.connection_status.emit(False)

    def on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
            count = data.get('count', 0)
            self.count_received.emit(count)
        except:
            pass

    def connect_broker(self):
        try:
            self.client.connect(self.broker, self.port, 60)
            self.running = True
            self.client.loop_start()
            return True
        except Exception as e:
            self.status_signal.emit(f"خطأ: {str(e)}")
            return False

    def disconnect(self):
        self.running = False
        self.client.loop_stop()
        self.client.disconnect()

    def send_command(self, cmd):
        """إرسال أمر للـ ESP32"""
        if self.client.is_connected():
            try:
                self.client.publish("bank/currency/control", cmd)
            except:
                pass

# ============================================
#   نافذة إعدادات MQTT
# ============================================
class MQTTSettingsDialog(QDialog):
    def __init__(self, broker, port, parent=None):
        super().__init__(parent)
        self.broker = broker
        self.port = port
        self.setWindowTitle("⚙️ إعدادات MQTT")
        self.setFixedSize(400, 250)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet("background:#111827; color:#e2e8f0;")
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("⚙️  إعدادات خادم MQTT")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title)

        layout.addWidget(QLabel("عنوان الخادم:"))
        self.broker_input = QLineEdit(self.broker)
        self.broker_input.setStyleSheet(
            "background:#0d1117; border:1px solid #334155; "
            "border-radius:6px; padding:8px; color:#e2e8f0;"
        )
        layout.addWidget(self.broker_input)

        layout.addWidget(QLabel("المنفذ:"))
        self.port_input = QLineEdit(str(self.port))
        self.port_input.setStyleSheet(
            "background:#0d1117; border:1px solid #334155; "
            "border-radius:6px; padding:8px; color:#e2e8f0;"
        )
        layout.addWidget(self.port_input)

        btn_layout = QHBoxLayout()
        btn_cancel = QPushButton("❌ إلغاء")
        btn_cancel.setFixedHeight(40)
        btn_cancel.setStyleSheet(
            "background:#374151; color:#fff; border-radius:8px; "
            "font-size:12px; font-weight:bold;"
        )
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_save = QPushButton("💾 حفظ")
        btn_save.setFixedHeight(40)
        btn_save.setStyleSheet(
            "background:#2563eb; color:#fff; border-radius:8px; "
            "font-size:12px; font-weight:bold;"
        )
        btn_save.clicked.connect(self.save_settings)
        btn_layout.addWidget(btn_save)

        layout.addLayout(btn_layout)

    def save_settings(self):
        try:
            self.broker = self.broker_input.text()
            self.port = int(self.port_input.text())
            self.accept()
        except:
            QMessageBox.warning(self, "خطأ", "رقم المنفذ غير صحيح!")

# ============================================
#   نافذة الإعدادات
# ============================================
class SettingsDialog(QDialog):
    def __init__(self, denominations, voice_enabled, parent=None):
        super().__init__(parent)
        self.denominations = list(denominations)
        self.voice_enabled = voice_enabled
        self.setWindowTitle("إعدادات البرنامج")
        self.setFixedSize(380, 500)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet("background:#111827; color:#e2e8f0;")
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("⚙️  إعدادات البرنامج")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#334155;")
        layout.addWidget(line)

        voice_label = QLabel("🎙️  النطق الصوتي")
        voice_label.setFont(QFont("Arial", 12, QFont.Bold))
        voice_label.setStyleSheet("color:#60a5fa;")
        layout.addWidget(voice_label)

        self.voice_checkbox = QCheckBox("تفعيل النطق الصوتي عند التأكيد")
        self.voice_checkbox.setFont(QFont("Arial", 11))
        self.voice_checkbox.setChecked(self.voice_enabled)
        self.voice_checkbox.setStyleSheet("""
            QCheckBox { color:#e2e8f0; padding:8px; }
            QCheckBox::indicator {
                width:20px; height:20px; border:2px solid #334155;
                border-radius:4px; background:#0d1117;
            }
            QCheckBox::indicator:checked {
                background:#2563eb; border-color:#2563eb;
            }
        """)
        layout.addWidget(self.voice_checkbox)

        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setStyleSheet("color:#334155;")
        layout.addWidget(line2)

        denom_label = QLabel("💰  إدارة الفئات المالية")
        denom_label.setFont(QFont("Arial", 12, QFont.Bold))
        denom_label.setStyleSheet("color:#4ade80;")
        layout.addWidget(denom_label)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget { 
                background:#0d1117; border:1px solid #334155; 
                border-radius:8px; padding:6px; color:#e2e8f0; font-size:14px; 
            }
            QListWidget::item { 
                padding:10px; border-bottom:1px solid #1e293b; 
                border-radius:4px; margin:2px; 
            }
            QListWidget::item:selected { background:#1e3a5f; color:#fff; }
            QListWidget::item:hover { background:#1e293b; }
        """)
        layout.addWidget(self.list_widget)
        self.refresh_list()

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ إضافة")
        self.btn_edit = QPushButton("✏️ تعديل")
        self.btn_delete = QPushButton("🗑️ حذف")

        for btn in [self.btn_add, self.btn_edit, self.btn_delete]:
            btn.setFixedHeight(36)
            btn.setFont(QFont("Arial", 11))
            btn_layout.addWidget(btn)

        self.btn_add.setStyleSheet("background:#15803d; color:#fff; border-radius:6px;")
        self.btn_edit.setStyleSheet("background:#2563eb; color:#fff; border-radius:6px;")
        self.btn_delete.setStyleSheet("background:#dc2626; color:#fff; border-radius:6px;")

        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)
        layout.addLayout(btn_layout)

        btn_save = QPushButton("💾  حفظ والإغلاق")
        btn_save.setFixedHeight(40)
        btn_save.setFont(QFont("Arial", 12, QFont.Bold))
        btn_save.setStyleSheet("background:#7c3aed; color:#fff; border-radius:8px;")
        btn_save.clicked.connect(self.save_and_close)
        layout.addWidget(btn_save)

    def refresh_list(self):
        self.list_widget.clear()
        for d in sorted(self.denominations):
            item = QListWidgetItem(f"  {d:,} ريال")
            item.setData(Qt.UserRole, d)
            self.list_widget.addItem(item)

    def add_item(self):
        val, ok = QInputDialog.getInt(self, "إضافة فئة", "اكتب قيمة الفئة:", 0, 1, 10000000)
        if ok and val > 0:
            if val in self.denominations:
                QMessageBox.warning(self, "تنبيه", "هذه الفئة موجودة بالفعل!")
            else:
                self.denominations.append(val)
                self.refresh_list()

    def edit_item(self):
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر فئة أولاً!")
            return
        old_val = item.data(Qt.UserRole)
        val, ok = QInputDialog.getInt(self, "تعديل فئة", "القيمة الجديدة:", old_val, 1, 10000000)
        if ok and val > 0:
            if val in self.denominations and val != old_val:
                QMessageBox.warning(self, "تنبيه", "هذه الفئة موجودة بالفعل!")
            else:
                self.denominations.remove(old_val)
                self.denominations.append(val)
                self.refresh_list()

    def delete_item(self):
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر فئة أولاً!")
            return
        if len(self.denominations) <= 1:
            QMessageBox.warning(self, "تنبيه", "لا يمكن حذف جميع الفئات!")
            return
        val = item.data(Qt.UserRole)
        reply = QMessageBox.question(
            self, "تأكيد",
            f"هل تريد حذف فئة {val:,} ريال؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.denominations.remove(val)
            self.refresh_list()

    def save_and_close(self):
        self.voice_enabled = self.voice_checkbox.isChecked()
        self.accept()

# ============================================
#   النافذة الرئيسية
# ============================================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        settings = load_settings()
        self.denominations = settings["denominations"]
        self.counting_speed = settings["counting_speed"]
        self.mqtt_broker = settings["mqtt_broker"]
        self.mqtt_port = settings["mqtt_port"]
        self.voice_enabled = settings["voice_enabled"]

        self.bill_count = 0
        self.is_counting = False
        self.counting_finished = False

        self.tafqeet = ArabicNumberConverter()
        self.tts = ArabicTTS()
        self.db = DatabaseManager()

        self.mqtt_thread = MQTTThread(self.mqtt_broker, self.mqtt_port)
        self.mqtt_thread.count_received.connect(self.on_count)
        self.mqtt_thread.status_signal.connect(self.on_status)
        self.mqtt_thread.connection_status.connect(self.on_connection_status)
        self.mqtt_thread.start()

        self.setWindowTitle("💵 نظام عد النقود الذكي - اليمن")
        self.setFixedSize(520, 850)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setup_ui()
        self.apply_styles()
        self.refresh_denominations()
        self.update_result()

        QTimer.singleShot(500, self.auto_connect)

    def auto_connect(self):
        self.mqtt_thread.connect_broker()

    def setup_ui(self):
        main = QVBoxLayout(self)
        main.setSpacing(0)
        main.setContentsMargins(0, 0, 0, 0)

        # الهيدر
        header = QWidget()
        header.setFixedHeight(65)
        header.setObjectName("header")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 0, 20, 0)

        self.title_label = QLabel("💵  نظام عد النقود - اليمن")
        self.title_label.setFont(QFont("Arial", 16, QFont.Bold))
        h_layout.addWidget(self.title_label)

        self.btn_mqtt_settings = QPushButton("🌐")
        self.btn_mqtt_settings.setFixedSize(38, 38)
        self.btn_mqtt_settings.setFont(QFont("Arial", 16))
        self.btn_mqtt_settings.setObjectName("btn_settings")
        self.btn_mqtt_settings.setToolTip("إعدادات MQTT")
        self.btn_mqtt_settings.clicked.connect(self.open_mqtt_settings)
        h_layout.addWidget(self.btn_mqtt_settings)

        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setFixedSize(38, 38)
        self.btn_settings.setFont(QFont("Arial", 16))
        self.btn_settings.setObjectName("btn_settings")
        self.btn_settings.setToolTip("الإعدادات")
        self.btn_settings.clicked.connect(self.open_settings)
        h_layout.addWidget(self.btn_settings)

        main.addWidget(header)

        # المحتوى
        content = QWidget()
        c_layout = QVBoxLayout(content)
        c_layout.setSpacing(12)
        c_layout.setContentsMargins(20, 16, 20, 16)

        self.status_label = QLabel("⚪  جاري الاتصال...")
        self.status_label.setFont(QFont("Arial", 10))
        self.status_label.setAlignment(Qt.AlignRight)
        self.status_label.setObjectName("status_label")
        c_layout.addWidget(self.status_label)

        # قسم العدد
        count_frame = QFrame()
        count_frame.setFrameShape(QFrame.Box)
        count_frame.setObjectName("count_frame")
        cf_layout = QVBoxLayout(count_frame)
        cf_layout.setContentsMargins(16, 12, 16, 12)

        count_title = QLabel("عدد الأوراق")
        count_title.setFont(QFont("Arial", 11))
        count_title.setAlignment(Qt.AlignRight)
        count_title.setObjectName("frame_title")
        cf_layout.addWidget(count_title)

        self.count_label = QLabel("0")
        self.count_label.setFont(QFont("Arial", 48, QFont.Bold))
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setObjectName("count_label")
        cf_layout.addWidget(self.count_label)

        c_layout.addWidget(count_frame)

        # قسم الفئة
        denom_frame = QFrame()
        denom_frame.setFrameShape(QFrame.Box)
        denom_frame.setObjectName("denom_frame")
        df_layout = QVBoxLayout(denom_frame)
        df_layout.setContentsMargins(16, 12, 16, 12)

        denom_title = QLabel("اختر الفئة")
        denom_title.setFont(QFont("Arial", 11))
        denom_title.setAlignment(Qt.AlignRight)
        denom_title.setObjectName("frame_title")
        df_layout.addWidget(denom_title)

        self.combo_denom = QComboBox()
        self.combo_denom.setFixedHeight(42)
        self.combo_denom.setFont(QFont("Arial", 13))
        self.combo_denom.setObjectName("combo_denom")
        self.combo_denom.currentIndexChanged.connect(self.update_result)
        df_layout.addWidget(self.combo_denom)

        c_layout.addWidget(denom_frame)

        # ✅ قسم سرعة العد - سريييييع جداً
        speed_frame = QFrame()
        speed_frame.setFrameShape(QFrame.Box)
        speed_frame.setObjectName("speed_frame")
        sf_layout = QVBoxLayout(speed_frame)
        sf_layout.setContentsMargins(16, 12, 16, 12)

        speed_title = QLabel("⚡ سرعة العد (ميلي ثانية)")
        speed_title.setFont(QFont("Arial", 11))
        speed_title.setAlignment(Qt.AlignRight)
        speed_title.setObjectName("frame_title")
        sf_layout.addWidget(speed_title)

        speed_layout = QHBoxLayout()
        self.speed_slider = QSlider(Qt.Horizontal)

        # ✅ سرعة فائقة جداً!
        self.speed_slider.setMinimum(10)      # ✅ 10ms = 100 ورقة/ثانية!
        self.speed_slider.setMaximum(2000)    # 2000ms = ورقة كل ثانيتين

        self.speed_slider.setValue(self.counting_speed)
        self.speed_slider.setTickPosition(QSlider.TicksBelow)
        self.speed_slider.setTickInterval(50)
        self.speed_slider.valueChanged.connect(self.on_speed_change)
        speed_layout.addWidget(self.speed_slider)

        self.speed_label = QLabel(f"{self.counting_speed}ms")
        self.speed_label.setFont(QFont("Arial", 11, QFont.Bold))
        self.speed_label.setObjectName("speed_label")
        self.speed_label.setMinimumWidth(70)
        self.speed_label.setAlignment(Qt.AlignCenter)
        speed_layout.addWidget(self.speed_label)

        sf_layout.addLayout(speed_layout)

        # ✅ إضافة مؤشر للسرعة
        speed_indicator = QLabel()
        speed_indicator.setAlignment(Qt.AlignCenter)
        speed_indicator.setObjectName("speed_indicator")
        self.speed_indicator = speed_indicator
        sf_layout.addWidget(speed_indicator)
        self.update_speed_indicator()

        c_layout.addWidget(speed_frame)

        # قسم النتيجة
        result_frame = QFrame()
        result_frame.setFrameShape(QFrame.Box)
        result_frame.setObjectName("result_frame")
        rf_layout = QVBoxLayout(result_frame)
        rf_layout.setContentsMargins(16, 12, 16, 12)

        result_title = QLabel("القيمة الإجمالية")
        result_title.setFont(QFont("Arial", 11))
        result_title.setAlignment(Qt.AlignRight)
        result_title.setObjectName("frame_title")
        rf_layout.addWidget(result_title)

        self.result_label = QLabel("0 ريال")
        self.result_label.setFont(QFont("Arial", 32, QFont.Bold))
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setObjectName("result_label")
        rf_layout.addWidget(self.result_label)

        self.calc_label = QLabel("")
        self.calc_label.setFont(QFont("Arial", 10))
        self.calc_label.setAlignment(Qt.AlignCenter)
        self.calc_label.setObjectName("calc_label")
        rf_layout.addWidget(self.calc_label)

        c_layout.addWidget(result_frame)

        # قسم التفقيط
        tafqeet_frame = QFrame()
        tafqeet_frame.setFrameShape(QFrame.Box)
        tafqeet_frame.setObjectName("tafqeet_frame")
        tf_layout = QVBoxLayout(tafqeet_frame)
        tf_layout.setContentsMargins(16, 12, 16, 12)

        tafqeet_title = QLabel("💬 المبلغ بالحروف (التفقيط)")
        tafqeet_title.setFont(QFont("Arial", 11))
        tafqeet_title.setAlignment(Qt.AlignRight)
        tafqeet_title.setObjectName("frame_title")
        tf_layout.addWidget(tafqeet_title)

        self.tafqeet_label = QLabel("صفر ريال يمني")
        self.tafqeet_label.setFont(QFont("Arial", 12))
        self.tafqeet_label.setAlignment(Qt.AlignCenter)
        self.tafqeet_label.setObjectName("tafqeet_label")
        self.tafqeet_label.setWordWrap(True)
        self.tafqeet_label.setMinimumHeight(60)
        tf_layout.addWidget(self.tafqeet_label)

        c_layout.addWidget(tafqeet_frame)

        # الأزرار
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_reset = QPushButton("🔄 تصفير")
        self.btn_reset.setFixedHeight(44)
        self.btn_reset.setFont(QFont("Arial", 12, QFont.Bold))
        self.btn_reset.setObjectName("btn_reset")
        self.btn_reset.clicked.connect(self.reset_counter)
        btn_row.addWidget(self.btn_reset)

        self.btn_start = QPushButton("▶️ بدء العد")
        self.btn_start.setFixedHeight(44)
        self.btn_start.setFont(QFont("Arial", 12, QFont.Bold))
        self.btn_start.setObjectName("btn_start")
        self.btn_start.clicked.connect(self.start_counter)
        btn_row.addWidget(self.btn_start)

        self.btn_stop = QPushButton("⏹️ إيقاف")
        self.btn_stop.setFixedHeight(44)
        self.btn_stop.setFont(QFont("Arial", 12, QFont.Bold))
        self.btn_stop.setObjectName("btn_stop")
        self.btn_stop.clicked.connect(self.stop_counter)
        btn_row.addWidget(self.btn_stop)

        c_layout.addLayout(btn_row)

        # زر الحفظ
        self.btn_confirm = QPushButton("✅  حفظ المعاملة")
        self.btn_confirm.setFixedHeight(48)
        self.btn_confirm.setFont(QFont("Arial", 13, QFont.Bold))
        self.btn_confirm.setObjectName("btn_confirm")
        self.btn_confirm.clicked.connect(self.confirm_deposit)
        self.btn_confirm.setEnabled(False)
        c_layout.addWidget(self.btn_confirm)

        main.addWidget(content)

    def apply_styles(self):
        self.setStyleSheet("""
            MainWindow { background:#0a0e1a; }
            QWidget#header { background:#111827; border-bottom:1px solid #1e293b; }
            QPushButton#btn_settings {
                background:#1e293b; border:1px solid #334155;
                border-radius:8px; color:#94a3b8;
            }
            QPushButton#btn_settings:hover { background:#334155; }
            QLabel#status_label { color:#64748b; }
            QFrame#count_frame, QFrame#denom_frame, QFrame#result_frame, 
            QFrame#speed_frame, QFrame#tafqeet_frame {
                background:#111827; border:1px solid #1e293b; border-radius:10px;
            }
            QLabel#frame_title { color:#94a3b8; }
            QLabel#count_label { color:#60a5fa; }
            QLabel#result_label { color:#4ade80; }
            QLabel#calc_label { color:#64748b; }
            QLabel#tafqeet_label { color:#fbbf24; }
            QLabel#speed_label { color:#60a5fa; }
            QLabel#speed_indicator { color:#94a3b8; font-size:10px; }
            QComboBox#combo_denom {
                background:#0d1117; border:1px solid #334155;
                border-radius:8px; color:#e2e8f0; padding-right:12px;
            }
            QComboBox#combo_denom:hover { border-color:#60a5fa; }
            QComboBox#combo_denom QAbstractItemView {
                background:#111827; color:#e2e8f0; border:1px solid #334155;
            }
            QSlider::groove:horizontal {
                border:1px solid #334155; height:8px;
                background:#0d1117; border-radius:4px;
            }
            QSlider::handle:horizontal {
                background:#2563eb; border:2px solid #1e3a8a;
                width:18px; margin:-5px 0; border-radius:9px;
            }
            QSlider::handle:horizontal:hover { background:#3b82f6; }
            QPushButton#btn_reset {
                background:#1e293b; border:1px solid #334155;
                border-radius:8px; color:#94a3b8;
            }
            QPushButton#btn_reset:hover { background:#334155; color:#e2e8f0; }
            QPushButton#btn_start {
                background:#2563eb; border:none;
                border-radius:8px; color:#fff;
            }
            QPushButton#btn_start:hover { background:#1d4ed8; }
            QPushButton#btn_stop {
                background:#dc2626; border:none;
                border-radius:8px; color:#fff;
            }
            QPushButton#btn_stop:hover { background:#b91c1c; }
            QPushButton#btn_confirm {
                background:#15803d; border:none;
                border-radius:8px; color:#fff;
            }
            QPushButton#btn_confirm:hover { background:#16a34a; }
            QPushButton#btn_confirm:disabled { background:#374151; color:#6b7280; }
        """)

    def refresh_denominations(self):
        self.combo_denom.clear()
        for d in sorted(self.denominations):
            self.combo_denom.addItem(f"  {d:,} ريال", d)

    def update_result(self):
        denom = self.combo_denom.currentData() or 0
        total = self.bill_count * denom
        self.result_label.setText(f"{total:,} ريال")
        self.calc_label.setText(f"{self.bill_count} × {denom:,} = {total:,}")

        tafqeet_text = self.tafqeet.convert(total)
        self.tafqeet_label.setText(tafqeet_text)

        self.btn_confirm.setEnabled(self.bill_count > 0 and self.counting_finished)

    def update_speed_indicator(self):
        """تحديث مؤشر السرعة"""
        speed = self.counting_speed
        if speed <= 50:
            text = "🚀 سرعة خارقة!"
            color = "#ef4444"
        elif speed <= 100:
            text = "⚡ سريع جداً"
            color = "#f59e0b"
        elif speed <= 300:
            text = "🏃 سريع"
            color = "#10b981"
        elif speed <= 1000:
            text = "🚶 عادي"
            color = "#60a5fa"
        else:
            text = "🐢 بطيء"
            color = "#94a3b8"

        self.speed_indicator.setText(text)
        self.speed_indicator.setStyleSheet(f"color:{color}; font-weight:bold;")

    def on_count(self, count):
        self.bill_count = count
        self.count_label.setText(str(count))
        self.counting_finished = False
        self.update_result()

    def on_status(self, msg):
        self.status_label.setText(f"📡 {msg}")

    def on_connection_status(self, connected):
        if connected:
            self.status_label.setText("🟢 متصل بالنظام")
            self.status_label.setStyleSheet("color:#4ade80;")
        else:
            self.status_label.setText("🔴 غير متصل")
            self.status_label.setStyleSheet("color:#dc2626;")

    def on_speed_change(self, value):
        self.counting_speed = value
        self.speed_label.setText(f"{value}ms")
        self.update_speed_indicator()
        if self.is_counting:
            self.mqtt_thread.send_command(f"SPEED:{value}")

    def start_counter(self):
        if not self.mqtt_thread.client.is_connected():
            QMessageBox.warning(self, "تنبيه", "يجب الاتصال بالنظام أولاً!")
            return

        denom = self.combo_denom.currentData()
        if not denom:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار الفئة أولاً!")
            return

        self.is_counting = True
        self.counting_finished = False
        self.mqtt_thread.send_command("START")
        self.mqtt_thread.send_command(f"SPEED:{self.counting_speed}")
        self.status_label.setText("🟡 جاري العد التلقائي...")

    def stop_counter(self):
        self.is_counting = False
        self.counting_finished = True
        self.mqtt_thread.send_command("STOP")
        self.status_label.setText("⏸️ تم إيقاف العد")
        self.update_result()

    def reset_counter(self):
        self.bill_count = 0
        self.is_counting = False
        self.counting_finished = False
        self.count_label.setText("0")
        self.update_result()
        self.mqtt_thread.send_command("RESET")

    def open_mqtt_settings(self):
        dialog = MQTTSettingsDialog(self.mqtt_broker, self.mqtt_port, self)
        if dialog.exec_() == QDialog.Accepted:
            self.mqtt_broker = dialog.broker
            self.mqtt_port = dialog.port
            self.save_all_settings()
            QMessageBox.information(
                self,
                "تم الحفظ",
                "تم حفظ إعدادات MQTT.\nأعد تشغيل البرنامج لتطبيق التغييرات."
            )

    def confirm_deposit(self):
        """تأكيد الإيداع مع النطق"""
        denom = self.combo_denom.currentData() or 0
        total = self.bill_count * denom
        tafqeet_text = self.tafqeet.convert(total)

        # ✅ النطق الصوتي
        if self.voice_enabled:
            self.status_label.setText("🎙️ جاري النطق...")
            QApplication.processEvents()

            try:
                self.tts.speak_confirmation(total, tafqeet_text)
                self.status_label.setText("✅ انتهى النطق")
            except Exception as e:
                print(f"خطأ في النطق: {e}")
                self.status_label.setText("⚠️ خطأ في النطق")

        msg = (
            f"تأكيد الإيداع\n\n"
            f"عدد الأوراق:    {self.bill_count}\n"
            f"الفئة:              {denom:,} ريال\n"
            f"المبلغ الإجمالي: {total:,} ريال\n\n"
            f"المبلغ بالحروف:\n{tafqeet_text}\n\n"
            f"هل تريد تأكيد الإيداع؟"
        )
        reply = QMessageBox.question(
            self, "تأكيد", msg,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            operator_name, ok = QInputDialog.getText(
                self, "اسم الموظف",
                "الرجاء إدخال اسم الموظف:"
            )

            if ok:
                transaction_id = self.db.save_transaction(
                    self.bill_count, denom, total,
                    tafqeet_text, operator_name
                )

                QMessageBox.information(
                    self, "نجاح ✓",
                    f"تم حفظ المعاملة بنجاح!\n"
                    f"رقم المعاملة: {transaction_id}\n"
                    f"المبلغ: {total:,} ريال"
                )
                self.reset_counter()

    def open_settings(self):
        dialog = SettingsDialog(self.denominations, self.voice_enabled, self)
        if dialog.exec_() == QDialog.Accepted:
            self.denominations = dialog.denominations
            self.voice_enabled = dialog.voice_enabled
            self.refresh_denominations()
            self.update_result()
            self.save_all_settings()

    def save_all_settings(self):
        save_settings(
            self.denominations,
            self.counting_speed,
            self.mqtt_broker,
            self.mqtt_port,
            self.voice_enabled
        )

    def closeEvent(self, event):
        self.save_all_settings()
        self.mqtt_thread.disconnect()
        self.mqtt_thread.quit()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())