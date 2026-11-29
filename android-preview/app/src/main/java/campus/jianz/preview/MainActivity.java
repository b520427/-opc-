package campus.jianz.preview;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashSet;

public final class MainActivity extends Activity {
    private static final String APP_ORIGIN = "https://appassets.androidplatform.net/";
    private static final int CHOOSE_IMAGE = 21;
    private static final int SAVE_CARD = 22;
    private WebView view;
    private Runnable detach;
    private boolean decidingBack;
    private String pendingCard;
    private ValueCallback<Uri[]> imageCallback;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (saved != null) pendingCard = saved.getString("pendingCard");
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        view = new WebView(this);
        updateBars();
        WebSettings settings = view.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setDomStorageEnabled(true);
        settings.setGeolocationEnabled(false);
        settings.setSupportMultipleWindows(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setBlockNetworkLoads(true);
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView web, WebResourceRequest request) {
                if (request.isForMainFrame() && request.hasGesture()) openTrial(request.getUrl());
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView web, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if ("data".equals(uri.getScheme()) || "about".equals(uri.getScheme())) return null;
                return new WebResourceResponse("text/plain", "UTF-8", 403, "Forbidden", Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
            }
        });
        view.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView web, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (imageCallback != null) imageCallback.onReceiveValue(null);
                imageCallback = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
                intent.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"image/jpeg", "image/png", "image/webp"});
                intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try { startActivityForResult(intent, CHOOSE_IMAGE); }
                catch (ActivityNotFoundException unavailable) {
                    imageCallback = null;
                    callback.onReceiveValue(null);
                    notice("设备上没有可用的图片选择器");
                }
                return true;
            }
        });
        view.addJavascriptInterface(new CardExport(), "JianzExport");
        view.addJavascriptInterface(new Workspace(), "JianzWorkspace");
        setContentView(view);
        try (InputStream input = getAssets().open("index.html")) {
            ByteArrayOutputStream page = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = input.read(buf)) != -1) page.write(buf, 0, n);
            view.loadDataWithBaseURL(APP_ORIGIN, new String(page.toByteArray(), StandardCharsets.UTF_8), "text/html", "UTF-8", null);
        } catch (IOException ex) { throw new IllegalStateException("Missing local preview", ex); }
        if (Build.VERSION.SDK_INT >= 33) detach = Back33.attach(this);
    }

    private void openTrial(Uri uri) {
        if (!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null || "appassets.androidplatform.net".equalsIgnoreCase(uri.getHost())) return;
        try { startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)); }
        catch (ActivityNotFoundException unavailable) { notice("设备上没有可用的浏览器"); }
    }

    // WebView can defer DOM storage writes beyond the lifetime of its host process.
    private final class Workspace {
        private static final long SELECTION_TICK_GAP_MS = 150;
        private boolean tickPending;
        private long nextTickAt;

        @JavascriptInterface public synchronized void selectionTick() {
            long requested = SystemClock.uptimeMillis();
            if (tickPending || requested < nextTickAt) return;
            tickPending = true;
            runOnUiThread(() -> {
                long now = SystemClock.uptimeMillis();
                synchronized (Workspace.this) {
                    tickPending = false;
                    nextTickAt = now + SELECTION_TICK_GAP_MS;
                }
                if (now - requested >= SELECTION_TICK_GAP_MS || view == null || isFinishing()
                        || isDestroyed() || !view.hasWindowFocus() || !view.isShown()) return;
                view.performHapticFeedback(Build.VERSION.SDK_INT >= 34
                        ? HapticFeedbackConstants.SEGMENT_TICK : HapticFeedbackConstants.CLOCK_TICK);
            });
        }

        @JavascriptInterface public String read() {
            return getSharedPreferences("studio", MODE_PRIVATE).getString("workspace.v1", null);
        }
        @JavascriptInterface public boolean write(String snapshot) {
            return getSharedPreferences("studio", MODE_PRIVATE).edit().putString("workspace.v1", snapshot).commit();
        }
    }

    private final class CardExport {
        @JavascriptInterface public void saveCard(String title, String html) {
            if (html == null || html.length() > 96000 || !html.startsWith("<!doctype html>")) return;
            runOnUiThread(() -> {
                if (pendingCard != null || isFinishing() || isDestroyed()) return;
                String name = title == null ? "作品" : title.replaceAll("[\\p{Cntrl}\\\\/:*?\"<>|]", "-");
                pendingCard = html;
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/html");
                intent.putExtra(Intent.EXTRA_TITLE, name + "-校内项目卡.html");
                try { startActivityForResult(intent, SAVE_CARD); }
                catch (ActivityNotFoundException unavailable) { pendingCard = null; notice("设备上没有可用的文件保存器"); }
            });
        }
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        if (pendingCard != null) state.putString("pendingCard", pendingCard);
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (uri != null && !"content".equals(uri.getScheme())) uri = null;
        if (code == CHOOSE_IMAGE && imageCallback != null) {
            LinkedHashSet<Uri> selected = new LinkedHashSet<>();
            if (uri != null) selected.add(uri);
            ClipData items = result == RESULT_OK && data != null ? data.getClipData() : null;
            if (items != null) {
                for (int i = 0; i < items.getItemCount(); i++) {
                    Uri image = items.getItemAt(i).getUri();
                    if (image != null && "content".equals(image.getScheme())) selected.add(image);
                }
            }
            imageCallback.onReceiveValue(selected.isEmpty() ? null : selected.toArray(new Uri[0]));
            imageCallback = null;
        } else if (code == SAVE_CARD) {
            String card = pendingCard;
            pendingCard = null;
            if (uri != null && card != null) writeCard(uri, card);
        }
    }

    private void writeCard(Uri uri, String html) {
        new Thread(() -> {
            try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                if (out == null) throw new IOException("Missing destination");
                out.write(html.getBytes(StandardCharsets.UTF_8));
            } catch (IOException | SecurityException error) { runOnUiThread(() -> notice("保存失败，请重新选择位置")); return; }
            runOnUiThread(() -> notice("项目卡已保存"));
        }).start();
    }
    private void notice(String text) { Toast.makeText(this, text, Toast.LENGTH_SHORT).show(); }
    private void updateBars() {
        // The offline page uses its light palette in both system appearance modes.
        // Preserve unrelated decor flags if Android changes them during a keyboard transition.
        View decor = getWindow().getDecorView();
        int lightBars = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        decor.setSystemUiVisibility(decor.getSystemUiVisibility() | lightBars);
        view.setBackgroundColor(Color.rgb(237, 242, 255));
    }
    @Override public void onConfigurationChanged(Configuration config) { super.onConfigurationChanged(config); updateBars(); }
    private void previous() {
        if (decidingBack || view == null) return;
        decidingBack = true;
        view.evaluateJavascript("typeof window.jianzBack==='function' && window.jianzBack()", value -> {
            decidingBack = false;
            if (!"true".equals(value) && !isFinishing() && !isDestroyed()) finishAfterTransition();
        });
    }
    @Override public void onBackPressed() { previous(); }
    @Override protected void onDestroy() {
        if (detach != null) detach.run();
        if (imageCallback != null) imageCallback.onReceiveValue(null);
        if (view != null) { view.removeJavascriptInterface("JianzWorkspace"); view.removeJavascriptInterface("JianzExport"); view.stopLoading(); view.destroy(); view = null; }
        super.onDestroy();
    }
    private static final class Back33 {
        static Runnable attach(MainActivity activity) {
            OnBackInvokedDispatcher dispatcher = activity.getOnBackInvokedDispatcher();
            OnBackInvokedCallback cb = activity::previous;
            dispatcher.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, cb);
            return () -> dispatcher.unregisterOnBackInvokedCallback(cb);
        }
    }
}
