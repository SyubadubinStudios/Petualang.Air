# The WebView calls these by name through window.petualangAndroid.
-keepclassmembers class studio.syubadubin.petualangair.AndroidHost {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes JavascriptInterface
