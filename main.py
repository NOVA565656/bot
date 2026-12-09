import os, threading, time, random, sqlite3
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.core.window import Window

# ✅ Import Android classes for WakeLock and Battery Optimization
from jnius import autoclass, cast
Context = autoclass('android.content.Context')
PowerManager = autoclass('android.os.PowerManager')
Intent = autoclass('android.content.Intent')
Settings = autoclass('android.provider.Settings')
Uri = autoclass('android.net.Uri')

import database as db
from analyzer import extract_potential_leads
from response_generator import generate_dm_response, provider, verify_api_key
from commenter import post_comment
from scraper import search_videos, get_video_comments
from config import NICHE_KEYWORDS

# --- CUSTOM UI WIDGETS ---
class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.padding = dp(15)
        self.spacing = dp(10)
        with self.canvas.before:
            Color(0.12, 0.12, 0.14, 1)
            self.rect = RoundedRectangle(radius=[dp(15)])
        self.bind(pos=self.update_rect, size=self.update_rect)
    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

class RoundedButton(Button):
    def __init__(self, bg_color=(0, 0.8, 1, 1), **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = (0, 0, 0, 0) 
        self.bg_color = bg_color
        with self.canvas.before:
            self.color_instruction = Color(*self.bg_color)
            self.rect = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self.update_rect, size=self.update_rect, state=self.on_state)
    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
    def on_state(self, instance, value):
        if value == 'down':
            self.color_instruction.rgba = (0.8, 0.8, 0.8, 1) 
        else:
            self.color_instruction.rgba = self.bg_color

class ModernInput(TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_active = ''
        self.background_color = (0.18, 0.18, 0.2, 1)
        self.foreground_color = (1, 1, 1, 1)
        self.cursor_color = (0, 0.8, 1, 1)
        self.hint_text_color = (0.6, 0.6, 0.6, 1)
        self.padding = [dp(10), dp(10)]
        self.font_size = sp(14)

# --- BACKEND LOGIC ---
def get_setting(k, d=""):
    con = sqlite3.connect(db.DB_PATH); c = con.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
    c.execute("SELECT v FROM settings WHERE k=?", (k,))
    row = c.fetchone(); con.close()
    return row[0] if row else d

def set_setting(k, v):
    con = sqlite3.connect(db.DB_PATH); c = con.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
    c.execute("INSERT OR REPLACE INTO settings (k,v) VALUES (?,?)", (k, v))
    con.commit(); con.close()

class Root(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=dp(15), spacing=dp(15), **kw)
        Window.clearcolor = (0.08, 0.08, 0.1, 1)
        
        # ✅ Status Header
        top_bar = BoxLayout(size_hint_y=None, height=dp(40))
        top_bar.add_widget(Label(text="[b]TikTok Bot[/b]", markup=True, halign="left", font_size=sp(22), color=(0, 0.8, 1, 1)))
        
        self.status_lbl = Label(text="IDLE", halign="right", bold=True, color=(1, 0.3, 0.3, 1)) # Red IDLE
        self.job_count = 0
        self.job_lbl = Label(text="Replies: 0", halign="right", color=(0.8, 0.8, 0.8, 1))
        
        top_bar.add_widget(self.job_lbl)
        top_bar.add_widget(self.status_lbl)
        self.add_widget(top_bar)

        main_scroll = ScrollView()
        scroll_layout = BoxLayout(orientation="vertical", spacing=dp(15), size_hint_y=None)
        scroll_layout.bind(minimum_height=scroll_layout.setter('height'))

        # API CARD
        api_card = Card(orientation="vertical", size_hint_y=None, height=dp(160))
        api_card.add_widget(Label(text="API Configuration", size_hint_y=None, height=dp(20), bold=True, color=(0.8, 0.8, 0.8, 1)))
        self.key_in = ModernInput(hint_text="Paste Custom API Key here...", password=True, size_hint_y=None, height=dp(45))
        self.key_in.text = get_setting("api_key")
        api_card.add_widget(self.key_in)

        btn_layout = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        self.prov_lbl = Label(text="", color=(0.6, 0.6, 0.6, 1))
        btn_layout.add_widget(self.prov_lbl)
        save_key_btn = RoundedButton(text="Verify & Save", bg_color=(0, 0.6, 0.8, 1), size_hint_x=0.5)
        save_key_btn.bind(on_release=lambda *a: self.save_key())
        btn_layout.add_widget(save_key_btn)
        api_card.add_widget(btn_layout)
        scroll_layout.add_widget(api_card)

        # ACCOUNT CARD
        acc_card = Card(orientation="vertical", size_hint_y=None, height=dp(240))
        acc_card.add_widget(Label(text="Account Details", size_hint_y=None, height=dp(20), bold=True, color=(0.8, 0.8, 0.8, 1)))
        
        self.name_in = ModernInput(hint_text="Account label (e.g. MyAccount1)", size_hint_y=None, height=dp(45))
        self.sess_in = ModernInput(hint_text="Paste sessionid cookie text here...", size_hint_y=None, height=dp(45))
        
        acc_card.add_widget(self.name_in)
        acc_card.add_widget(self.sess_in)
            
        save_acc_btn = RoundedButton(text="Save Account", bg_color=(0.2, 0.6, 0.2, 1), size_hint_y=None, height=dp(45))
        save_acc_btn.bind(on_release=lambda *a: self.save_account())
        acc_card.add_widget(save_acc_btn)
        
        scroll_layout.add_widget(acc_card)

        # START BUTTON
        self.start_btn = RoundedButton(text="START BOT", bg_color=(0.8, 0.1, 0.3, 1), size_hint_y=None, height=dp(60), font_size=sp(20), bold=True)
        self.start_btn.bind(on_release=lambda *a: self.start())
        scroll_layout.add_widget(self.start_btn)

        # LOG CONSOLE
        log_card = Card(orientation="vertical", size_hint_y=None, height=dp(250))
        log_card.add_widget(Label(text="Console Output", size_hint_y=None, height=dp(20), bold=True, color=(0.8, 0.8, 0.8, 1)))
        log_scroll = ScrollView()
        self.log = Label(text="> System Ready...\n", size_hint_y=None, halign="left", valign="top", font_name="Roboto", color=(0, 1, 0, 1))
        self.log.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
        self.log.bind(width=lambda instance, value: setattr(instance, "text_size", (value, None)))
        log_scroll.add_widget(self.log)
        self.log.bind(texture_size=lambda *args: setattr(log_scroll, "scroll_y", 0))
        log_card.add_widget(log_scroll)
        scroll_layout.add_widget(log_card)

        main_scroll.add_widget(scroll_layout)
        self.add_widget(main_scroll)
        self.refresh_provider()

    def refresh_provider(self):
        p = provider()
        self.prov_lbl.text = f"Provider: {p.upper()}" if p != "none" else "Provider: none"

    def say(self, m):
        Clock.schedule_once(lambda dt: setattr(self.log, "text", self.log.text + f"> {m}\n"))

    def update_status(self, is_running):
        def _update(dt):
            if is_running:
                self.status_lbl.text = "RUNNING"
                self.status_lbl.color = (0, 1, 0, 1) # Green
            else:
                self.status_lbl.text = "IDLE"
                self.status_lbl.color = (1, 0.3, 0.3, 1) # Red
        Clock.schedule_once(_update, 0)

    def request_battery_exemption(self):
        # ✅ Pops up Android system dialog to ignore battery optimization
        try:
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            intent = Intent()
            intent.setAction(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
            intent.setData(Uri.parse("package:" + activity.getPackageName()))
            activity.startActivity(intent)
        except Exception as e:
            self.say(f"Battery exemption request failed: {e}")

    def save_key(self):
        k = self.key_in.text.strip()
        if not k: 
            self.say("Key cannot be empty")
            return

        self.say("Verifying API Key... Please wait.")
        
        def _verify_thread():
            success, msg = verify_api_key(k)
            def _update_ui(dt):
                if success:
                    set_setting("api_key", k)
                    os.environ["BOT_API_KEY"] = k
                    self.refresh_provider()
                    self.say(f"✅ {msg}")
                else:
                    self.say(f"❌ {msg}")
            Clock.schedule_once(_update_ui, 0)

        threading.Thread(target=_verify_thread, daemon=True).start()

    def save_account(self):
        if not (self.name_in.text.strip() and self.sess_in.text.strip()):
            self.say("Label and sessionid required")
            return
        db.add_account(self.name_in.text.strip(), self.sess_in.text.strip(), "")
        self.say("Account saved manually")
        self.name_in.text = self.sess_in.text = ""

    def start(self, auto_resume=False):
        if self.status_lbl.text == "RUNNING":
            return # Prevent double clicking
            
        k = get_setting("api_key")
        if not k:
            self.say("Error: Add an API key first")
            return
        os.environ["BOT_API_KEY"] = k
        
        # ✅ Save state to DB so it auto-resumes if Android kills it
        set_setting("bot_running", "1")
        
        self.update_status(True)
        self.job_count = 0
        self.job_lbl.text = "Replies: 0"
        
        if auto_resume:
            self.say("♻️ Resuming previous session...")
        else:
            self.say("Starting Bot Thread...")
            self.request_battery_exemption() # Ask for permission on manual start
            
        threading.Thread(target=self.run_bot, daemon=True).start()

    def run_bot(self):
        # ✅ KEEP APP ALIVE IN BACKGROUND
        wake_lock = None
        try:
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            pm = cast(PowerManager, activity.getSystemService(Context.POWER_SERVICE))
            wake_lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "TikTokBot::BackgroundTask")
            wake_lock.acquire()
            self.say("WakeLock acquired (Running in background)")
        except Exception as e:
            self.say(f"WakeLock failed: {e}")

        accts = db.get_active_accounts()
        if not accts:
            self.say("Error: No accounts saved")
            self.update_status(False)
            set_setting("bot_running", "0")
            return
            
        for acct in accts:
            self.say(f"Processing Account: {acct['name']}")
            for kw in NICHE_KEYWORDS[:3]:
                try:
                    for v in search_videos(kw, acct["session_id"], count=3):
                        cs = get_video_comments(v["id"], acct["session_id"])
                        for lead in extract_potential_leads(cs)[:2]:
                            if db.is_already_replied(lead["comment_id"]): continue
                            reply = generate_dm_response(lead["text"], lead["author"])
                            if post_comment(v["id"], reply, acct["session_id"]):
                                db.mark_comment_replied(acct["id"], lead["comment_id"], v["id"], reply)
                                self.say(f"Replied to @{lead['author']}")
                                self.job_count += 1
                                Clock.schedule_once(lambda dt: setattr(self.job_lbl, "text", f"Replies: {self.job_count}"), 0)
                            else:
                                self.say(f"Failed to reply to @{lead['author']}")
                            time.sleep(random.randint(45, 120))
                except Exception as e:
                    self.say(f"Error: {e}")
                    
        self.say("Run complete. Bot is idle.")
        self.update_status(False)
        
        # ✅ Mark as finished in DB
        set_setting("bot_running", "0")
        
        try:
            if wake_lock:
                wake_lock.release()
        except:
            pass

class BotApp(App):
    def build(self):
        db.DB_PATH = os.path.join(self.user_data_dir, "bot.db")
        db.init_db()
        return Root()

    def on_start(self):
        # ✅ AUTO-RESUME LOGIC
        # Check if the database says it was running when it died
        if get_setting("bot_running") == "1":
            Clock.schedule_once(lambda dt: self.root.start(auto_resume=True), 1.0)

if __name__ == "__main__":
    BotApp().run()