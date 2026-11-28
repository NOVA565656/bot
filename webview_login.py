from jnius import autoclass, PythonJavaClass, java_method
from kivy.clock import Clock
from kivy.metrics import dp
import traceback

PythonActivity = autoclass('org.kivy.android.PythonActivity')
WebView = autoclass('android.webkit.WebView')
WebViewClient = autoclass('android.webkit.WebViewClient')
CookieManager = autoclass('android.webkit.CookieManager')
FrameLayout = autoclass('android.widget.FrameLayout')
FrameLayoutParams = autoclass('android.widget.FrameLayout$LayoutParams')
Button = autoclass('android.widget.Button')
Color = autoclass('android.graphics.Color')
View = autoclass('android.view.View')

_keep_refs = {}

class ButtonListener(PythonJavaClass):
    __javainterfaces__ = ['android/view/View$OnClickListener']
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
    @java_method('(Landroid/view/View;)V')
    def onClick(self, view):
        self.callback()

# ✅ FIX 1: THE DEEP LINK BLOCKER (From your guide)
class MyWebViewClient(PythonJavaClass):
    __javainterfaces__ = ['android/webkit/WebViewClient']
    
    @java_method('(Landroid/webkit/WebView;Ljava/lang/String;)Z')
    def shouldOverrideUrlLoading(self, view, url):
        return self._handle_url(url)
        
    @java_method('(Landroid/webkit/WebView;Landroid/webkit/WebResourceRequest;)Z')
    def shouldOverrideUrlLoading(self, view, request):
        if request is None:
            return False
        return self._handle_url(request.getUrl().toString())
        
    def _handle_url(self, url):
        if not url:
            return False
        # Block intent://, snssdk://, etc., to prevent the app from crashing
        if url.startswith("intent://") or url.startswith("snssdk://") or "onelink.me" in url:
            print(f"[WebView] Blocked deep link: {url}")
            return True
        return False

def open_login(on_captured):
    def _open():
        try:
            activity = PythonActivity.mActivity
            
            frame = FrameLayout(activity)
            frame.setBackgroundColor(Color.parseColor("#1E1E24"))
            _keep_refs['frame'] = frame

            web = WebView(activity)
            # ✅ FIX 2: FORCE SOFTWARE RENDERING (Prevents 32-bit OpenGL crashes)
            web.setLayerType(View.LAYER_TYPE_SOFTWARE, None)
            
            web.getSettings().setJavaScriptEnabled(True)
            web.getSettings().setDomStorageEnabled(True)
            web.getSettings().setDatabaseEnabled(True)
            web.getSettings().setUserAgentString("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36")
            
            client = MyWebViewClient()
            web.setWebViewClient(client)
            _keep_refs['client'] = client

            web.loadUrl("https://www.tiktok.com/login")
            _keep_refs['web'] = web

            # Fill the screen (-1 is MATCH_PARENT)
            lp_web = FrameLayoutParams(-1, -1)
            frame.addView(web, lp_web)

            btn = Button(activity)
            btn.setText("SAVE & CLOSE")
            btn.setBackgroundColor(Color.parseColor("#FE2C55"))
            btn.setTextColor(Color.parseColor("#FFFFFF"))

            def do_save():
                # Using native CookieManager (much safer than JS bridge)
                cm = CookieManager.getInstance()
                cookie = cm.getCookie("https://www.tiktok.com") or ""
                _close(frame)
                Clock.schedule_once(lambda dt: on_captured(cookie), 0)

            listener = ButtonListener(do_save)
            _keep_refs['listener'] = listener
            btn.setOnClickListener(listener)

            # Put button at the bottom (-2 is WRAP_CONTENT)
            lp_btn = FrameLayoutParams(-1, -2)
            # Gravity.BOTTOM (80) | Gravity.CENTER_HORIZONTAL (1) = 81
            lp_btn.gravity = 81 
            
            margin_px = int(dp(20))
            lp_btn.setMargins(margin_px, margin_px, margin_px, margin_px)
            
            frame.addView(btn, lp_btn)

            # 4. Add the overlay to Kivy and force it to the front
            activity.addContentView(frame, FrameLayoutParams(-1, -1))
            frame.bringToFront()
            
        except Exception as e:
            Clock.schedule_once(lambda dt: on_captured(f"ERROR: {str(e)}"), 0)

    PythonActivity.mActivity.runOnUiThread(_open)

def _close(frame):
    try:
        frame.setVisibility(8) # View.GONE
        parent = frame.getParent()
        if parent:
            parent.removeView(frame)
        frame.removeAllViews()
    except Exception as e:
        print(f"Close error: {e}")
    _keep_refs.clear()