package studio.syubadubin.petualangair;

import android.app.Activity;
import android.util.AtomicFile;
import android.util.Log;
import android.webkit.JavascriptInterface;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Set;

/**
 * Exposed to the page as {@code window.petualangAndroid}; shell.js adapts it to the same
 * {@code petualangHost} surface the Electron preload provides. Save access is synchronous because
 * the C# domain layer persists through ordinary synchronous file calls.
 */
final class AndroidHost {
    private static final String TAG = "PetualangAir";
    private static final Set<String> SAVE_NAMES = Set.of("save.json", "save.json.previous");
    // Same limit order of magnitude as a real save (a few KB); anything far larger is not a save.
    private static final int MAX_SAVE_CHARS = 1 << 20;

    private final Activity activity;
    private final File saveDirectory;

    AndroidHost(Activity activity) {
        this.activity = activity;
        // Same layout as the desktop builds: <app data>/PetualangAir/save.json.
        this.saveDirectory = new File(activity.getFilesDir(), "PetualangAir");
    }

    private AtomicFile saveFile(String name) {
        if (name == null || !SAVE_NAMES.contains(name)) throw new IllegalArgumentException("Unknown save file: " + name);
        return new AtomicFile(new File(saveDirectory, name));
    }

    @JavascriptInterface
    public String platform() {
        return "android";
    }

    @JavascriptInterface
    public String readSave(String name) {
        try {
            AtomicFile file = saveFile(name);
            if (!file.getBaseFile().exists()) return null;
            return new String(file.readFully(), StandardCharsets.UTF_8);
        } catch (IOException | IllegalArgumentException error) {
            Log.w(TAG, "readSave " + name, error);
            return null;
        }
    }

    @JavascriptInterface
    public boolean writeSave(String name, String text) {
        if (text == null || text.length() > MAX_SAVE_CHARS) return false;
        AtomicFile file;
        try {
            file = saveFile(name);
        } catch (IllegalArgumentException error) {
            Log.w(TAG, "writeSave", error);
            return false;
        }
        if (!saveDirectory.isDirectory() && !saveDirectory.mkdirs()) return false;
        FileOutputStream stream = null;
        try {
            // AtomicFile writes a temporary copy and swaps it in, like the desktop hosts.
            stream = file.startWrite();
            stream.write(text.getBytes(StandardCharsets.UTF_8));
            file.finishWrite(stream);
            return true;
        } catch (IOException error) {
            if (stream != null) file.failWrite(stream);
            Log.e(TAG, "writeSave " + name, error);
            return false;
        }
    }

    @JavascriptInterface
    public void quit() {
        activity.runOnUiThread(activity::finishAndRemoveTask);
    }

    @JavascriptInterface
    public void toggleFullscreen() {
        // The game is always immersive on Android; re-hide the system bars if the player revealed them.
        activity.runOnUiThread(() -> {
            if (activity instanceof MainActivity main) main.enterImmersive();
        });
    }
}
