from jnius import autoclass, PythonJavaClass, java_method
from android.runnable import run_on_ui_thread
from kivy.clock import Clock

PythonActivity = autoclass('org.kivy.android.PythonActivity')
WebView = autoclass('android.webkit.WebView')
CookieManager = autoclass('android.webkit.CookieManager')
FrameLayout = autoclass('android.widget.FrameLayout')
FrameLayoutParams = autoclass('android.widget.FrameLayout$LayoutParams')
View = autoclass('android.view.View')
Button = autoclass('android.widget.Button')
Color = autoclass('android.graphics.Color')

_refs = {}

class ClickListener(PythonJavaClass):
    __javainterfaces__ = ['android/view/View$OnClickListener']
    def __init__(self, cb):
        super().__init__()
        self.cb = cb
    @java_method('(Landroid/view/View;)V')
    def onClick(self, v):
        self.cb()

@run_on_ui_thread
def open_login(on_captured):
    try:
        activity = PythonActivity.mActivity
        
        layout = FrameLayout(activity)
        _refs['layout'] = layout
        
        web = WebView(activity)
        web.getSettings().setJavaScriptEnabled(True)
        web.getSettings().setDomStorageEnabled(True)
        
        # ✅ FORCE SOFTWARE RENDERING (Prevents OpenGL crash)
        web.setLayerType(View.LAYER_TYPE_SOFTWARE, None) 
        
        web.loadUrl("https://www.tiktok.com/login")
        _refs['web'] = web
        
        layout.addView(web, FrameLayoutParams(-1, -1))
        
        btn = Button(activity)
        btn.setText("SAVE & CLOSE")
        btn.setBackgroundColor(Color.parseColor("#FE2C55"))
        btn.setTextColor(Color.parseColor("#FFFFFF"))
        
        def save():
            cm = CookieManager.getInstance()
            c = cm.getCookie("https://www.tiktok.com") or ""
            _close()
            Clock.schedule_once(lambda dt: on_captured(c), 0)
            
        listener = ClickListener(save)
        _refs['listener'] = listener
        btn.setOnClickListener(listener)
        
        lp = FrameLayoutParams(-1, -2)
        lp.gravity = 81 # BOTTOM | CENTER_HORIZONTAL
        lp.setMargins(30, 30, 30, 30)
        layout.addView(btn, lp)
        
        activity.addContentView(layout, FrameLayoutParams(-1, -1))
        
    except Exception as e:
        Clock.schedule_once(lambda dt: on_captured(f"ERROR: {str(e)}"), 0)

@run_on_ui_thread
def _close():
    if 'layout' in _refs:
        layout = _refs['layout']
        layout.setVisibility(8)
        parent = layout.getParent()
        if parent:
            parent.removeView(layout)
    _refs.clear()