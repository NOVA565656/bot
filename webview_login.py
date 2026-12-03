from jnius import autoclass
from kivy.app import App

PythonActivity = autoclass('org.kivy.android.PythonActivity')
Intent = autoclass('android.content.Intent')
Uri = autoclass('android.net.Uri')
CookieManager = autoclass('android.webkit.CookieManager')

def open_login(on_captured):
    # 1. Save the callback so we can use it when the user returns to the app
    App.get_running_app()._login_callback = on_captured
    
    # 2. Launch the browser
    activity = PythonActivity.mActivity
    intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.tiktok.com/login"))
    activity.startActivity(intent)

def get_cookies():
    # Helper function to grab cookies
    cm = CookieManager.getInstance()
    return cm.getCookie("https://www.tiktok.com") or ""