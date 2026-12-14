package studio.syubadubin.petualangair;

import android.content.res.AssetManager;
import android.webkit.WebResourceResponse;

import androidx.annotation.NonNull;
import androidx.webkit.WebViewAssetLoader;

import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Serves assets/wwwroot with explicit MIME types. WebAssembly must be application/wasm for streaming
 * compilation and ES modules must be JavaScript, which the platform's guesses do not guarantee.
 * Keep this list in step with contentTypes in desktop/main.cjs.
 */
final class GameAssetHandler implements WebViewAssetLoader.PathHandler {
    private static final Map<String, String> CONTENT_TYPES = new HashMap<>();

    static {
        CONTENT_TYPES.put("html", "text/html");
        CONTENT_TYPES.put("js", "text/javascript");
        CONTENT_TYPES.put("mjs", "text/javascript");
        CONTENT_TYPES.put("css", "text/css");
        CONTENT_TYPES.put("json", "application/json");
        CONTENT_TYPES.put("wasm", "application/wasm");
        CONTENT_TYPES.put("glb", "model/gltf-binary");
        CONTENT_TYPES.put("ogg", "audio/ogg");
        CONTENT_TYPES.put("png", "image/png");
        CONTENT_TYPES.put("jpg", "image/jpeg");
        CONTENT_TYPES.put("svg", "image/svg+xml");
        CONTENT_TYPES.put("dat", "application/octet-stream");
        CONTENT_TYPES.put("txt", "text/plain");
    }

    private final AssetManager assets;

    GameAssetHandler(AssetManager assets) {
        this.assets = assets;
    }

    static String contentType(String path) {
        int dot = path.lastIndexOf('.');
        String extension = dot < 0 ? "" : path.substring(dot + 1).toLowerCase(Locale.ROOT);
        String type = CONTENT_TYPES.get(extension);
        return type != null ? type : "application/octet-stream";
    }

    @Override
    public WebResourceResponse handle(@NonNull String path) {
        String relative = path.isEmpty() ? "index.html" : path;
        if (relative.contains("..") || relative.startsWith("/")) return notFound(403, "Forbidden");
        try {
            InputStream body = assets.open("wwwroot/" + relative, AssetManager.ACCESS_STREAMING);
            String type = contentType(relative);
            String encoding = type.startsWith("text/") || type.equals("application/json") || type.equals("image/svg+xml") ? "utf-8" : null;
            WebResourceResponse response = new WebResourceResponse(type, encoding, body);
            Map<String, String> headers = new HashMap<>();
            headers.put("Cache-Control", "no-cache");
            response.setResponseHeaders(headers);
            return response;
        } catch (IOException missing) {
            return notFound(404, "Not Found");
        }
    }

    private static WebResourceResponse notFound(int status, String reason) {
        return new WebResourceResponse("text/plain", "utf-8", status, reason, null, null);
    }
}
