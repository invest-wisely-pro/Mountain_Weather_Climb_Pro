package it.montagna.taccuino;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.UiModeManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

/**
 * Contenitore del Taccuino di Montagna: apre l'app dal tuo sito GitHub a schermo intero,
 * come Leonida e gli Atlanti. Livello, punti salvati e funzionamento offline li gestisce la pagina stessa.
 * In più permette alla pagina di usare la posizione GPS ("Vicino a me"), chiedendo il permesso ad Android.
 */
public class MainActivity extends Activity {

    private static final String APP_PATH = "montagna/";
    private static final int REQ_POS = 7;

    private String geoOrigin;
    private GeolocationPermissions.Callback geoCallback;

    private WebView web;
    private boolean tv;

    private String startUrl() {
        return BuildConfig.BASE_URL + APP_PATH + "?tv=" + (tv ? "1" : "0");
    }

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        tv = isTelevision();

        web = new WebView(this);
        web.setBackgroundColor(0xFF1C2B36);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);          // livello e punti salvati stanno qui
        s.setGeolocationEnabled(true);         // per "Vicino a me"
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setBuiltInZoomControls(true);        // pizzico per ingrandire la mappa
        s.setDisplayZoomControls(false);
        // Con la rete si scarica sempre la pagina aggiornata (niente copie vecchie del browser);
        // senza rete l'app mostra l'ultima versione salvata dal service worker.
        s.setCacheMode(isOnline() ? WebSettings.LOAD_NO_CACHE : WebSettings.LOAD_CACHE_ELSE_NETWORK);
        s.setUserAgentString(s.getUserAgentString() + " MontagnaApp/" + BuildConfig.VERSION_NAME + (tv ? " TV" : ""));

        web.addJavascriptInterface(new Bridge(), "MontagnaAndroid");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);
        web.requestFocus();

        if (state == null || web.restoreState(state) == null) {
            web.loadUrl(startUrl());
        }
    }

    private boolean isTelevision() {
        UiModeManager um = (UiModeManager) getSystemService(Context.UI_MODE_SERVICE);
        boolean modeTv = um != null && um.getCurrentModeType() == Configuration.UI_MODE_TYPE_TELEVISION;
        return modeTv || getPackageManager().hasSystemFeature("android.software.leanback");
    }

    @SuppressWarnings("deprecation")
    private boolean isOnline() {
        try {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
            NetworkInfo ni = cm == null ? null : cm.getActiveNetworkInfo();
            return ni != null && ni.isConnected();
        } catch (Exception e) {
            return true;
        }
    }

    private void toast(final String text) {
        runOnUiThread(() -> Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show());
    }

    private void showOffline() {
        String html = "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='background:#1C2B36;color:#EDF2F6;font-family:sans-serif;margin:0;height:100vh;"
                + "display:flex;align-items:center;justify-content:center;text-align:center'>"
                + "<div style='padding:24px;max-width:520px'><h2>Non riesco a collegarmi</h2>"
                + "<p style='color:#9DB0C0'>Controlla la connessione. Dopo la prima apertura l'app "
                + "mostra le ultime previsioni anche senza rete.</p>"
                + "<button autofocus onclick='MontagnaAndroid.reload()' style='font-size:20px;padding:12px 28px;"
                + "border-radius:24px;border:0;background:#2D6A96;color:#fff;font-weight:700'>Riprova</button></div></body></html>";
        web.loadDataWithBaseURL(null, html, "text/html", "utf-8", null);
    }

    private void openOutside(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException e) {
            toast("Nessuna app per aprire questo link");
        }
    }

    /** L'app resta qui; le fonti (siti esterni) si aprono nel browser. */
    private boolean route(Uri u) {
        String scheme = u.getScheme();
        if (scheme == null) return false;
        if (!scheme.equals("http") && !scheme.equals("https")) {
            openOutside(u);
            return true;
        }
        Uri base = Uri.parse(BuildConfig.BASE_URL);
        String path = u.getPath() == null ? "" : u.getPath();
        String bp = base.getPath() == null ? "/" : base.getPath();
        if (u.getHost() != null && u.getHost().equalsIgnoreCase(base.getHost()) && path.startsWith(bp + APP_PATH)) {
            return false;
        }
        openOutside(u);
        return true;
    }

    private final class Client extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            return route(r.getUrl());
        }

        @Override
        @SuppressWarnings("deprecation")
        public boolean shouldOverrideUrlLoading(WebView v, String url) {
            return route(Uri.parse(url));
        }

        @Override
        public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (r.isForMainFrame()) showOffline();
        }

        @Override
        @SuppressWarnings("deprecation")
        public void onReceivedError(WebView v, int code, String desc, String failingUrl) {
            if (Build.VERSION.SDK_INT < 23 && failingUrl != null && failingUrl.startsWith("http")) showOffline();
        }
    }

    /** La pagina chiede la posizione: se Android non l'ha ancora permessa, la chiede all'utente. */
    private final class Chrome extends WebChromeClient {
        @Override
        public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
            if (Build.VERSION.SDK_INT < 23
                    || checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                    || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
                callback.invoke(origin, true, false);
                return;
            }
            geoOrigin = origin;
            geoCallback = callback;
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_POS);
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        if (code != REQ_POS || geoCallback == null) return;
        boolean ok = false;
        for (int r : res) ok |= r == PackageManager.PERMISSION_GRANTED;
        geoCallback.invoke(geoOrigin, ok, false);
        geoCallback = null;
        geoOrigin = null;
    }

    /** Funzioni che la pagina può chiamare. */
    private final class Bridge {
        @JavascriptInterface
        public void reload() {
            runOnUiThread(() -> web.loadUrl(startUrl()));
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        if (web != null) web.saveState(out);
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) {
            web.onResume();
            web.requestFocus();
        }
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.stopLoading();
            web.destroy();
        }
        super.onDestroy();
    }
}
