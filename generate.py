import os, shutil, zlib, struct, math, subprocess

def wf(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def make_icon(path, sz=192): 
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    c, ro, ri = sz / 2.0, sz * 0.46, sz * 0.39
    for y in range(sz):
        raw.append(0)
        for x in range(sz):
            d = math.hypot(x - c, y - c)
            if d > ro: raw.extend((0, 0, 0, 0))
            elif d >= ri:
                a = math.degrees(math.atan2(y - c, x - c))
                raw.extend((255, 107, 0, 255) if -150 <= a <= -30 else (48, 54, 64, 255))
            else:
                nx, ny = (x - c) / ri, (y - c) / ri
                ty = -0.32 * math.sin(nx * 3.2)
                if -0.65 <= nx <= 0.65 and abs(ny - ty) < 0.11: raw.extend((255, 107, 0, 255))
                elif math.hypot(nx - 0.65, ny + 0.32 * math.sin(0.65 * 3.2)) < 0.14: raw.extend((255, 255, 255, 255))
                else: raw.extend((14, 16, 20, 255))
    def ch(t, d): return struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack("!IIBBBBB", sz, sz, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(bytes(raw), 9)) + ch(b"IEND", b"")
    with open(path, "wb") as f: f.write(png)

has_ks = subprocess.run(["git", "ls-files", "--error-unmatch", "release.keystore"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
if not has_ks: open(".need_keystore_export", "w").close()
elif os.path.exists(".need_keystore_export"): os.remove(".need_keystore_export")

for d in ("app/src/main/java", "app/src/main/res", "mobile/src/main/java", "mobile/src/main/res"):
    if os.path.exists(d): shutil.rmtree(d)

wf("build.gradle.kts", r"""plugins {
    id("com.android.application") version "8.4.1" apply false
    id("org.jetbrains.kotlin.android") version "1.9.23" apply false
}
""")

wf("settings.gradle.kts", r"""pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "SkiTracker"
include(":app", ":mobile")
""")

wf("gradle.properties", r"""org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
""")

wf("app/build.gradle.kts", r"""plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.skitracker.wear"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.skitracker.wear"
        minSdk = 30
        targetSdk = 34
        versionCode = 5
        versionName = "1.2.1"
    }
    signingConfigs {
        create("release") {
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true; enableV2Signing = true; enableV3Signing = false
        }
    }
    buildTypes { release { isMinifyEnabled = false; signingConfig = signingConfigs.getByName("release") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    lint { checkReleaseBuilds = false }
}
dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.wear:wear:1.3.0")
    implementation("androidx.wear:wear-ongoing:1.0.0")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("com.google.android.gms:play-services-wearable:18.2.0")
    implementation("com.google.android.gms:play-services-location:21.3.0")
}
tasks.configureEach {
    if (name == "assembleRelease") {
        dependsOn(":mobile:assembleRelease")
        doLast {
            val outDir = layout.buildDirectory.dir("outputs/apk/release").get().asFile
            outDir.mkdirs()
            val mobApk = rootProject.file("mobile/build/outputs/apk/release/mobile-release.apk")
            if (mobApk.exists()) mobApk.copyTo(outDir.resolve("mobile-release.apk"), overwrite = true)
            val ks = rootProject.file("release.keystore")
            if (ks.exists() && rootProject.file(".need_keystore_export").exists()) {
                ks.copyTo(outDir.resolve("RENAME_TO_release.keystore.apk"), overwrite = true)
            }
        }
    }
}
""")

wf("mobile/build.gradle.kts", r"""plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.skitracker.wear"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.skitracker.wear"
        minSdk = 26
        targetSdk = 34
        versionCode = 5
        versionName = "1.2.1"
    }
    signingConfigs {
        create("release") {
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true; enableV2Signing = true; enableV3Signing = false
        }
    }
    buildTypes { release { isMinifyEnabled = false; signingConfig = signingConfigs.getByName("release") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    lint { checkReleaseBuilds = false }
}
dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("androidx.fragment:fragment:1.7.1")
    implementation("com.google.android.gms:play-services-wearable:18.2.0")
}
""")

make_icon("app/src/main/res/drawable-nodpi/ic_launcher.png")
make_icon("mobile/src/main/res/drawable-nodpi/ic_launcher.png")
wf("app/src/main/res/values/strings.xml", '<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="app_name">Трекер</string></resources>\n')
wf("mobile/src/main/res/values/strings.xml", '<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="app_name">Трекер Мост</string></resources>\n')

# --- MOBILE ---
wf("mobile/src/main/AndroidManifest.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <application android:allowBackup="true" android:icon="@drawable/ic_launcher" android:label="@string/app_name">
        <activity android:name=".MainActivity" android:exported="true" android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter>
            <intent-filter><action android:name="android.intent.action.SEND" /><category android:name="android.intent.category.DEFAULT" /><data android:mimeType="*/*" /></intent-filter>
            <intent-filter><action android:name="android.intent.action.VIEW" /><category android:name="android.intent.category.DEFAULT" /><category android:name="android.intent.category.BROWSABLE" /><data android:scheme="content" android:mimeType="*/*" /><data android:scheme="file" android:mimeType="*/*" /></intent-filter>
        </activity>
        <service android:name=".PhoneWearService" android:exported="true">
            <intent-filter><action android:name="com.google.android.gms.wearable.CHANNEL_EVENT" /><data android:scheme="wear" android:host="*" android:pathPrefix="/skitracker" /></intent-filter>
        </service>
    </application>
</manifest>
""")

wf("mobile/src/main/java/com/skitracker/wear/PhoneWearService.kt", r"""package com.skitracker.wear

import android.app.*
import android.content.*
import android.net.Uri
import android.os.*
import android.provider.MediaStore
import androidx.core.app.NotificationCompat
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.*
import java.io.File

class PhoneWearService : WearableListenerService() {
    override fun onChannelOpened(channel: ChannelClient.Channel) {
        val path = channel.path
        if (!path.startsWith("/skitracker/fit/") && !path.startsWith("/skitracker/gpx/")) return
        val fileName = path.substringAfterLast('/').ifEmpty { "workout.fit" }
        val isFit = path.startsWith("/skitracker/fit/")
        val client = Wearable.getChannelClient(this)
        Thread {
            try {
                val bytes = Tasks.await(client.getInputStream(channel)).use { it.readBytes() }
                try { Tasks.await(client.close(channel)) } catch (_: Exception) {}
                if (bytes.isNotEmpty()) { saveToDownloads(fileName, bytes, isFit); notifySaved(fileName, isFit) }
            } catch (_: Exception) { try { client.close(channel) } catch (_: Exception) {} }
        }.start()
    }

    private fun saveToDownloads(fileName: String, bytes: ByteArray, isFit: Boolean) {
        val mime = if (isFit) "application/octet-stream" else "application/gpx+xml"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val v = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                put(MediaStore.MediaColumns.MIME_TYPE, mime)
                put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/SkiTracker")
            }
            contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v)?.let { uri ->
                contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
            }
        } else {
            val dir = File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "SkiTracker").apply { mkdirs() }
            File(dir, fileName).writeBytes(bytes)
        }
    }

    private fun notifySaved(fileName: String, isFit: Boolean) {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val chId = "skitracker_sync"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) nm.createNotificationChannel(NotificationChannel(chId, "Синхронизация часов", NotificationManager.IMPORTANCE_DEFAULT))
        val url = if (isFit) "https://fit.suunto.com" else "https://www.sports-tracker.com"
        val pi = PendingIntent.getActivity(this, fileName.hashCode(), Intent(Intent.ACTION_VIEW, Uri.parse(url)), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val n = NotificationCompat.Builder(this, chId).setSmallIcon(R.drawable.ic_launcher)
            .setContentTitle("Сохранено в Downloads/SkiTracker")
            .setContentText("$fileName — нажмите, чтобы открыть Suunto")
            .setContentIntent(pi).setAutoCancel(true).build()
        try { nm.notify(fileName.hashCode(), n) } catch (_: SecurityException) {}
    }
}
""")

wf("mobile/src/main/java/com/skitracker/wear/MainActivity.kt", r"""package com.skitracker.wear

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.OpenableColumns
import android.view.Gravity
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.Wearable

class MainActivity : ComponentActivity() {
    private lateinit var statusView: TextView
    private val pickGpx = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> if (uri != null) sendGpx(uri, false) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        extractUri(intent)?.let { sendGpx(it, true); return }

        val dp = resources.displayMetrics.density
        val pad = (24 * dp).toInt()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_HORIZONTAL
            setBackgroundColor(0xFF111316.toInt()); setPadding(pad, (48 * dp).toInt(), pad, pad)
        }
        val title = TextView(this).apply { text = "Трекер Мост (Suunto)"; textSize = 22f; setTextColor(Color.WHITE); setPadding(0, 0, 0, (12 * dp).toInt()) }
        statusView = TextView(this).apply { text = "Проверка связи с часами..."; textSize = 14f; setTextColor(0xFF94A3B8.toInt()); setPadding(0, 0, 0, (28 * dp).toInt()) }
        fun btn(t: String, bg: Int, f: () -> Unit) = Button(this).apply {
            text = t; setTextColor(Color.WHITE); setBackgroundColor(bg)
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, (52 * dp).toInt()).apply { bottomMargin = (14 * dp).toInt() }
            setOnClickListener { f() }
        }
        root.addView(title); root.addView(statusView)
        root.addView(btn("Отправить .gpx трек на часы", 0xFF2563EB.toInt()) { pickGpx.launch(arrayOf("*/*")) })
        root.addView(btn("Открыть fit.suunto.com", 0xFF16A34A.toInt()) { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://fit.suunto.com"))) })
        root.addView(btn("Обновить статус часов", 0xFF23272F.toInt()) { refreshStatus() })
        setContentView(root)

        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        refreshStatus()
    }

    @Suppress("DEPRECATION")
    private fun extractUri(i: Intent?): Uri? = when (i?.action) {
        Intent.ACTION_SEND -> i.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)
        Intent.ACTION_VIEW -> i.data
        else -> null
    }

    private fun refreshStatus() = Thread {
        try {
            val nodes = Tasks.await(Wearable.getNodeClient(this).connectedNodes)
            val m = if (nodes.isEmpty()) "Часы не подключены по Bluetooth" else "Подключены: " + nodes.joinToString { it.displayName }
            runOnUiThread { statusView.text = m }
        } catch (e: Exception) { runOnUiThread { statusView.text = "Нет Wear OS сервиса: ${e.message}" } }
    }.start()

    private fun sendGpx(uri: Uri, finishAfter: Boolean) {
        var name = "route.gpx"
        contentResolver.query(uri, null, null, null, null)?.use { c ->
            val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (idx >= 0 && c.moveToFirst()) name = c.getString(idx) ?: name
        }
        val safe = name.replace(Regex("[^a-zA-Z0-9._-]"), "_")
        Thread {
            try {
                val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: throw IllegalStateException("Пустой файл")
                val nodes = Tasks.await(Wearable.getNodeClient(this).connectedNodes)
                if (nodes.isEmpty()) throw IllegalStateException("Часы не найдены")
                val cc = Wearable.getChannelClient(this)
                for (n in nodes) {
                    val ch = Tasks.await(cc.openChannel(n.id, "/skitracker/gpx/$safe"))
                    Tasks.await(cc.getOutputStream(ch)).use { it.write(bytes); it.flush() }
                    try { Tasks.await(cc.close(ch)) } catch (_: Exception) {}
                }
                runOnUiThread { Toast.makeText(this, "Трек отправлен на часы: $safe", Toast.LENGTH_LONG).show(); if (finishAfter) finish() }
            } catch (e: Exception) {
                runOnUiThread { Toast.makeText(this, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show(); if (finishAfter) finish() }
            }
        }.start()
    }
}
""")

# --- WEAR (:app) ---
wf("app/src/main/AndroidManifest.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.type.watch" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
    <uses-permission android:name="android.permission.BODY_SENSORS" />
    <uses-permission android:name="android.permission.ACTIVITY_RECOGNITION" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_LOCATION" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_HEALTH" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <application android:allowBackup="true" android:icon="@drawable/ic_launcher" android:label="@string/app_name">
        <uses-library android:name="com.google.android.wearable" android:required="false" />
        <meta-data android:name="com.google.android.wearable.standalone" android:value="true" />
        <activity android:name=".MainActivity" android:exported="true" android:launchMode="singleInstance" android:label="@string/app_name" android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter>
        </activity>
        <service android:name=".TrackerService" android:exported="false" android:foregroundServiceType="location|health" />
        <service android:name=".WatchGpxListenerService" android:exported="true">
            <intent-filter><action android:name="com.google.android.gms.wearable.CHANNEL_EVENT" /><data android:scheme="wear" android:host="*" android:pathPrefix="/skitracker/gpx" /></intent-filter>
        </service>
    </application>
</manifest>
""")

wf("app/src/main/java/com/skitracker/wear/ModelsAndStorage.kt", r"""package com.skitracker.wear

import android.content.Context
import android.os.BatteryManager
import java.io.File
import java.util.Locale
import kotlin.math.*

enum class SportType(val title: String, val fitCode: Int, val defaultKmh: Boolean) {
    SKI_XC("Лыжные гонки", 12, false),
    KAYAK("Байдарка", 41, true),
    RUN("Бег на улице", 1, false),
    HIKE("Поход", 17, false),
    OTHER("Другое", 0, false);
    companion object { fun fromName(s: String) = values().firstOrNull { it.name == s } ?: SKI_XC }
}

data class LatLon(val lat: Double, val lon: Double)
data class TrackPoint(val tMs: Long, val lat: Double, val lon: Double, val altM: Double, val hr: Int, val cad: Int, val speedMs: Float, val distM: Double)
data class WorkoutSummary(
    val id: String, val startMs: Long, val elapsedMs: Long, val activeMs: Long,
    val distM: Double, val avgHr: Int, val maxHr: Int, val ascentM: Double,
    val descentM: Double, val sport: SportType, val synced: Boolean, val zoneSec: IntArray,
    val startBat: Int = -1, val endBat: Int = -1
)
data class PreloadedRoute(val id: String, val name: String, val points: List<LatLon>, val totalDistM: Double)

object HrZones {
    fun zoneOf(hr: Int, maxHr: Int = 190): Int = if (hr <= 0) 0 else when (hr * 100 / maxHr) { in 0..59 -> 1; in 60..69 -> 2; in 70..79 -> 3; in 80..89 -> 4; else -> 5 }
    fun colorOf(z: Int): Int = when (z) { 1 -> 0xFF38BDF8.toInt(); 2 -> 0xFF2DD4BF.toInt(); 3 -> 0xFF22C55E.toInt(); 4 -> 0xFFF59E0B.toInt(); 5 -> 0xFFEF4444.toInt(); else -> 0xFF64748B.toInt() }
    fun dimColorOf(z: Int): Int = when (z) { 1 -> 0xFF1D5C7A.toInt(); 2 -> 0xFF17665D.toInt(); 3 -> 0xFF1B5E3A.toInt(); 4 -> 0xFF7A520B.toInt(); 5 -> 0xFF7A2323.toInt(); else -> 0xFF374151.toInt() }
}

object GeoMath {
    fun distM(a1: Double, o1: Double, a2: Double, o2: Double): Double {
        val dA = Math.toRadians(a2 - a1); val dO = Math.toRadians(o2 - o1)
        val a = sin(dA / 2).pow(2) + cos(Math.toRadians(a1)) * cos(Math.toRadians(a2)) * sin(dO / 2).pow(2)
        return 12742000.0 * atan2(sqrt(a), sqrt(1 - a))
    }
    fun routeLen(pts: List<LatLon>): Double { var s = 0.0; for (i in 1 until pts.size) s += distM(pts[i - 1].lat, pts[i - 1].lon, pts[i].lat, pts[i].lon); return s }
}

object WorkoutStore {
    private fun wDir(c: Context) = File(c.filesDir, "workouts").apply { mkdirs() }
    fun routesDir(c: Context) = File(c.filesDir, "routes").apply { mkdirs() }
    private fun dCsv(c: Context) = File(c.filesDir, "draft.csv")
    private fun dMeta(c: Context) = File(c.filesDir, "draft.meta")

    fun startDraft(c: Context, sp: SportType, startMs: Long, startBat: Int) {
        dCsv(c).writeText("")
        dMeta(c).writeText("${sp.name}|$startMs|0|0|0|0|$startBat\n")
    }
    fun appendDraftPoint(c: Context, p: TrackPoint, actMs: Long, asc: Double, desc: Double, z: IntArray, startBat: Int) {
        dCsv(c).appendText(String.format(Locale.US, "%d,%.7f,%.7f,%.1f,%d,%d,%.2f,%.2f\n", p.tMs, p.lat, p.lon, p.altM, p.hr, p.cad, p.speedMs, p.distM))
        val prev = dMeta(c).takeIf { it.exists() }?.readText()?.trim()?.split("|")
        dMeta(c).writeText(String.format(Locale.US, "%s|%s|%d|%.1f|%.1f|%s|%d\n", prev?.getOrNull(0) ?: "SKI_XC", prev?.getOrNull(1) ?: p.tMs, actMs, asc, desc, z.joinToString(","), startBat))
    }
    fun hasDraft(c: Context) = dCsv(c).let { it.exists() && it.length() > 40 }
    fun clearDraft(c: Context) { dCsv(c).delete(); dMeta(c).delete() }

    fun recoverDraft(c: Context): WorkoutSummary? {
        if (!hasDraft(c)) return null
        val m = dMeta(c).takeIf { it.exists() }?.readText()?.trim()?.split("|") ?: return null
        val pts = loadCsv(dCsv(c)); if (pts.isEmpty()) { clearDraft(c); return null }
        val sp = SportType.fromName(m.getOrElse(0) { "SKI_XC" })
        val st = m.getOrNull(1)?.toLongOrNull() ?: System.currentTimeMillis()
        val act = (m.getOrNull(2)?.toLongOrNull() ?: 0L).coerceAtLeast(1000L)
        val z = IntArray(5); m.getOrNull(5)?.split(",")?.forEachIndexed { i, v -> if (i < 5) z[i] = v.toIntOrNull() ?: 0 }
        val sBat = m.getOrNull(6)?.toIntOrNull() ?: -1
        val eBat = (c.getSystemService(Context.BATTERY_SERVICE) as BatteryManager).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).let { if (it in 1..100) it else -1 }
        val hrs = pts.map { it.hr }.filter { it > 0 }
        val s = WorkoutSummary("w_$st", st, (pts.last().tMs - st).coerceAtLeast(act), act, pts.last().distM, if (hrs.isNotEmpty()) hrs.average().roundToInt() else 0, hrs.maxOrNull() ?: 0, m.getOrNull(3)?.toDoubleOrNull() ?: 0.0, m.getOrNull(4)?.toDoubleOrNull() ?: 0.0, sp, false, z, sBat, eBat)
        saveWorkout(c, s, pts); clearDraft(c); return s
    }

    fun saveWorkout(c: Context, s: WorkoutSummary, pts: List<TrackPoint>) {
        val sb = StringBuilder(pts.size * 54)
        for (p in pts) sb.append(String.format(Locale.US, "%d,%.7f,%.7f,%.1f,%d,%d,%.2f,%.2f\n", p.tMs, p.lat, p.lon, p.altM, p.hr, p.cad, p.speedMs, p.distM))
        File(wDir(c), "${s.id}.csv").writeText(sb.toString()); writeMeta(c, s)
    }

    fun writeMeta(c: Context, s: WorkoutSummary) = File(wDir(c), "${s.id}.meta").writeText(
        String.format(Locale.US, "%s|%d|%d|%d|%.2f|%d|%d|%.1f|%.1f|%s|%d|%s|%d|%d\n", s.id, s.startMs, s.elapsedMs, s.activeMs, s.distM, s.avgHr, s.maxHr, s.ascentM, s.descentM, s.sport.name, if (s.synced) 1 else 0, s.zoneSec.joinToString(","), s.startBat, s.endBat)
    )

    fun markSynced(c: Context, id: String) = listWorkouts(c).firstOrNull { it.id == id }?.let { writeMeta(c, it.copy(synced = true)) }
    fun deleteWorkout(c: Context, id: String) { File(wDir(c), "$id.meta").delete(); File(wDir(c), "$id.csv").delete() }
    fun listWorkouts(c: Context) = (wDir(c).listFiles { f -> f.name.endsWith(".meta") } ?: emptyArray()).mapNotNull { parseMeta(it) }.sortedByDescending { it.startMs }
    fun loadPoints(c: Context, id: String) = loadCsv(File(wDir(c), "$id.csv"))

    private fun parseMeta(f: File): WorkoutSummary? = try {
        val p = f.readText().trim().split("|"); val z = IntArray(5)
        p.getOrNull(11)?.split(",")?.forEachIndexed { i, v -> if (i < 5) z[i] = v.toIntOrNull() ?: 0 }
        val sb = p.getOrNull(12)?.toIntOrNull() ?: -1
        val eb = p.getOrNull(13)?.toIntOrNull() ?: -1
        WorkoutSummary(p[0], p[1].toLong(), p[2].toLong(), p[3].toLong(), p[4].toDouble(), p[5].toInt(), p[6].toInt(), p[7].toDouble(), p[8].toDouble(), SportType.fromName(p[9]), p[10] == "1", z, sb, eb)
    } catch (_: Exception) { null }

    private fun loadCsv(f: File): List<TrackPoint> {
        if (!f.exists()) return emptyList()
        val out = ArrayList<TrackPoint>()
        f.forEachLine { l ->
            val p = l.split(",")
            if (p.size >= 8) try { out.add(TrackPoint(p[0].toLong(), p[1].toDouble(), p[2].toDouble(), p[3].toDouble(), p[4].toInt(), p[5].toInt(), p[6].toFloat(), p[7].toDouble())) } catch (_: Exception) {}
        }
        return out
    }

    fun listRoutes(c: Context): List<PreloadedRoute> {
        val out = ArrayList<PreloadedRoute>()
        (routesDir(c).listFiles { f -> f.name.endsWith(".gpx", true) } ?: emptyArray()).sortedByDescending { it.lastModified() }.forEach { f ->
            val pts = parseGpx(f.readText()); if (pts.size >= 2) out.add(PreloadedRoute(f.name, f.nameWithoutExtension, pts, GeoMath.routeLen(pts)))
        }
        return out
    }

    fun routeFromWorkout(c: Context, s: WorkoutSummary): PreloadedRoute? {
        val pts = loadPoints(c, s.id).filter { !it.lat.isNaN() && !it.lon.isNaN() && (it.lat != 0.0 || it.lon != 0.0) }.map { LatLon(it.lat, it.lon) }
        return if (pts.size < 2) null else PreloadedRoute(s.id, "${s.sport.title} (${String.format(Locale.US, "%.1f", s.distM / 1000.0)} км)", pts, GeoMath.routeLen(pts))
    }

    fun parseGpx(xml: String): List<LatLon> {
        val pts = ArrayList<LatLon>()
        val rx1 = Regex("lat\\s*=\\s*[\"']([-0-9.]+)[\"'][^>]*lon\\s*=\\s*[\"']([-0-9.]+)[\"']")
        for (m in rx1.findAll(xml)) { val a = m.groupValues[1].toDoubleOrNull(); val o = m.groupValues[2].toDoubleOrNull(); if (a != null && o != null) pts.add(LatLon(a, o)) }
        if (pts.isEmpty()) {
            val rx2 = Regex("lon\\s*=\\s*[\"']([-0-9.]+)[\"'][^>]*lat\\s*=\\s*[\"']([-0-9.]+)[\"']")
            for (m in rx2.findAll(xml)) { val o = m.groupValues[1].toDoubleOrNull(); val a = m.groupValues[2].toDoubleOrNull(); if (a != null && o != null) pts.add(LatLon(a, o)) }
        }
        return pts
    }
}
""")

wf("app/src/main/java/com/skitracker/wear/Exporters.kt", r"""package com.skitracker.wear

import android.content.Context
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.*
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.*

object FitWriter {
    private const val EPOCH = 631065600L
    private val CRC = intArrayOf(0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401, 0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400)
    private fun crc16(d: ByteArray, len: Int): Int {
        var c = 0
        for (i in 0 until len) {
            val b = d[i].toInt() and 0xFF
            var t = CRC[c and 0xF]; c = ((c ushr 4) and 0x0FFF) xor t xor CRC[b and 0xF]
            t = CRC[c and 0xF]; c = ((c ushr 4) and 0x0FFF) xor t xor CRC[(b ushr 4) and 0xF]
        }
        return c and 0xFFFF
    }
    private fun ByteArrayOutputStream.u8(v: Int) = write(v and 0xFF)
    private fun ByteArrayOutputStream.u16(v: Int) { write(v and 0xFF); write((v ushr 8) and 0xFF) }
    private fun ByteArrayOutputStream.u32(v: Long) { write((v and 0xFF).toInt()); write(((v ushr 8) and 0xFF).toInt()); write(((v ushr 16) and 0xFF).toInt()); write(((v ushr 24) and 0xFF).toInt()) }
    private fun ft(ms: Long) = ((ms / 1000L) - EPOCH).coerceAtLeast(0L)
    private fun semi(deg: Double) = if (deg.isNaN() || deg == 0.0) 0x7FFFFFFF else (deg * (2147483648.0 / 180.0)).roundToInt()
    private fun ByteArrayOutputStream.def(loc: Int, glob: Int, f: Array<IntArray>) { u8(0x40 or loc); u8(0); u8(0); u16(glob); u8(f.size); for (x in f) { u8(x[0]); u8(x[1]); u8(x[2]) } }

    fun build(s: WorkoutSummary, pts: List<TrackPoint>): ByteArray {
        val b = ByteArrayOutputStream()
        val st = ft(s.startMs); val en = ft(if (pts.isNotEmpty()) pts.last().tMs else s.startMs + s.elapsedMs)
        b.def(0, 0, arrayOf(intArrayOf(0, 1, 0x00), intArrayOf(1, 2, 0x84), intArrayOf(2, 2, 0x84), intArrayOf(3, 4, 0x8C), intArrayOf(4, 4, 0x86)))
        b.u8(0); b.u8(4); b.u16(255); b.u16(1); b.u32(123456L); b.u32(st)
        b.def(1, 21, arrayOf(intArrayOf(253, 4, 0x86), intArrayOf(0, 1, 0x00), intArrayOf(1, 1, 0x00), intArrayOf(4, 1, 0x02)))
        b.u8(1); b.u32(st); b.u8(0); b.u8(0); b.u8(0)
        b.def(2, 20, arrayOf(intArrayOf(253, 4, 0x86), intArrayOf(0, 4, 0x85), intArrayOf(1, 4, 0x85), intArrayOf(5, 4, 0x86), intArrayOf(78, 4, 0x86), intArrayOf(73, 4, 0x86), intArrayOf(3, 1, 0x02), intArrayOf(4, 1, 0x02)))
        for (p in pts) {
            b.u8(2); b.u32(ft(p.tMs)); b.u32(semi(p.lat).toLong()); b.u32(semi(p.lon).toLong())
            b.u32((p.distM * 100.0).roundToLong().coerceAtLeast(0L))
            b.u32(if (p.altM.isNaN()) 0xFFFFFFFFL else ((p.altM + 500.0) * 5.0).roundToLong().coerceAtLeast(0L))
            b.u32((p.speedMs * 1000.0).roundToLong().coerceAtLeast(0L))
            b.u8(if (p.hr in 1..254) p.hr else 0xFF); b.u8(if (p.cad in 1..254) p.cad else 0xFF)
        }
        b.u8(1); b.u32(en); b.u8(0); b.u8(4); b.u8(0)
        val cm = (s.distM * 100.0).roundToLong().coerceAtLeast(0L)
        val aHr = if (s.avgHr in 1..254) s.avgHr else 0xFF; val mHr = if (s.maxHr in 1..254) s.maxHr else 0xFF
        val asc = s.ascentM.roundToInt().coerceIn(0, 65000); val dsc = s.descentM.roundToInt().coerceIn(0, 65000)
        b.def(3, 19, arrayOf(intArrayOf(253, 4, 0x86), intArrayOf(2, 4, 0x86), intArrayOf(7, 4, 0x86), intArrayOf(8, 4, 0x86), intArrayOf(9, 4, 0x86), intArrayOf(15, 1, 0x02), intArrayOf(16, 1, 0x02), intArrayOf(21, 2, 0x84), intArrayOf(22, 2, 0x84), intArrayOf(25, 1, 0x00)))
        b.u8(3); b.u32(en); b.u32(st); b.u32(s.elapsedMs); b.u32(s.activeMs); b.u32(cm); b.u8(aHr); b.u8(mHr); b.u16(asc); b.u16(dsc); b.u8(s.sport.fitCode)
        b.def(4, 18, arrayOf(intArrayOf(253, 4, 0x86), intArrayOf(2, 4, 0x86), intArrayOf(5, 1, 0x00), intArrayOf(6, 1, 0x00), intArrayOf(7, 4, 0x86), intArrayOf(8, 4, 0x86), intArrayOf(9, 4, 0x86), intArrayOf(16, 1, 0x02), intArrayOf(17, 1, 0x02), intArrayOf(22, 2, 0x84), intArrayOf(23, 2, 0x84), intArrayOf(25, 2, 0x84), intArrayOf(26, 2, 0x84)))
        b.u8(4); b.u32(en); b.u32(st); b.u8(s.sport.fitCode); b.u8(0); b.u32(s.elapsedMs); b.u32(s.activeMs); b.u32(cm); b.u8(aHr); b.u8(mHr); b.u16(asc); b.u16(dsc); b.u16(0); b.u16(1)
        b.def(5, 34, arrayOf(intArrayOf(253, 4, 0x86), intArrayOf(0, 4, 0x86), intArrayOf(1, 2, 0x84), intArrayOf(2, 1, 0x00), intArrayOf(3, 1, 0x00), intArrayOf(4, 1, 0x00)))
        b.u8(5); b.u32(en); b.u32(s.activeMs); b.u16(1); b.u8(0); b.u8(26); b.u8(1)
        val data = b.toByteArray()
        val hdr = ByteArrayOutputStream().apply {
            u8(14); u8(0x20); u16(2132); u32(data.size.toLong()); write(".FIT".toByteArray(Charsets.US_ASCII))
            val h12 = toByteArray(); u16(crc16(h12, 12))
        }.toByteArray()
        val out = ByteArrayOutputStream(hdr.size + data.size + 2).apply { write(hdr); write(data) }
        val comb = out.toByteArray(); out.u16(crc16(comb, comb.size))
        return out.toByteArray()
    }
}

object GpxWriter {
    fun build(s: WorkoutSummary, pts: List<TrackPoint>): ByteArray {
        val df = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply { timeZone = TimeZone.getTimeZone("UTC") }
        val sb = StringBuilder(pts.size * 130 + 256)
        sb.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n")
        sb.append("<gpx version=\"1.1\" creator=\"SkiTracker\" xmlns=\"http://www.topografix.com/GPX/1/1\" xmlns:gpxtpx=\"http://www.garmin.com/xmlschemas/TrackPointExtension/v1\">\n")
        sb.append("<trk><name>${s.sport.title}</name><type>${s.sport.name}</type><trkseg>\n")
        for (p in pts) {
            if (p.lat.isNaN() || p.lon.isNaN() || (p.lat == 0.0 && p.lon == 0.0)) continue
            sb.append(String.format(Locale.US, "<trkpt lat=\"%.7f\" lon=\"%.7f\">", p.lat, p.lon))
            if (!p.altM.isNaN()) sb.append(String.format(Locale.US, "<ele>%.1f</ele>", p.altM))
            sb.append("<time>${df.format(Date(p.tMs))}</time>")
            if (p.hr > 0 || p.cad > 0) {
                sb.append("<extensions><gpxtpx:TrackPointExtension>")
                if (p.hr > 0) sb.append("<gpxtpx:hr>${p.hr}</gpxtpx:hr>")
                if (p.cad > 0) sb.append("<gpxtpx:cad>${p.cad}</gpxtpx:cad>")
                sb.append("</gpxtpx:TrackPointExtension></extensions>")
            }
            sb.append("</trkpt>\n")
        }
        sb.append("</trkseg></trk></gpx>\n")
        return sb.toString().toByteArray(Charsets.UTF_8)
    }
}

object WatchTransfer {
    fun sendToPhone(ctx: Context, s: WorkoutSummary, asGpx: Boolean, onDone: (Boolean, String) -> Unit) = Thread {
        try {
            val pts = WorkoutStore.loadPoints(ctx, s.id)
            val ext = if (asGpx) "gpx" else "fit"
            val bytes = if (asGpx) GpxWriter.build(s, pts) else FitWriter.build(s, pts)
            val fn = "${s.sport.name.lowercase(Locale.US)}_${SimpleDateFormat("yyyyMMdd_HHmm", Locale.US).format(Date(s.startMs))}.$ext"
            val nodes = Tasks.await(Wearable.getNodeClient(ctx).connectedNodes)
            if (nodes.isEmpty()) { onDone(false, "Телефон не подключен"); return@Thread }
            val cc = Wearable.getChannelClient(ctx)
            for (n in nodes) {
                val ch = Tasks.await(cc.openChannel(n.id, "/skitracker/$ext/$fn"))
                Tasks.await(cc.getOutputStream(ch)).use { it.write(bytes); it.flush() }
                try { Tasks.await(cc.close(ch)) } catch (_: Exception) {}
            }
            if (!asGpx) WorkoutStore.markSynced(ctx, s.id)
            onDone(true, "Отправлено: $fn")
        } catch (e: Exception) { onDone(false, e.message ?: "Ошибка Bluetooth") }
    }.start()
}

class WatchGpxListenerService : WearableListenerService() {
    override fun onChannelOpened(channel: ChannelClient.Channel) {
        if (!channel.path.startsWith("/skitracker/gpx/")) return
        val n = channel.path.substringAfterLast('/').ifEmpty { "route.gpx" }
        val safe = if (n.endsWith(".gpx", true)) n else "$n.gpx"
        val cc = Wearable.getChannelClient(this)
        Thread {
            try {
                val b = Tasks.await(cc.getInputStream(channel)).use { it.readBytes() }
                try { Tasks.await(cc.close(channel)) } catch (_: Exception) {}
                if (b.isNotEmpty()) File(WorkoutStore.routesDir(this), safe).writeBytes(b)
            } catch (_: Exception) { try { cc.close(channel) } catch (_: Exception) {} }
        }.start()
    }
}
""")

wf("app/src/main/java/com/skitracker/wear/TrackerService.kt", r"""package com.skitracker.wear

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.*
import android.hardware.*
import android.location.Location
import android.os.*
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.wear.ongoing.OngoingActivity
import androidx.wear.ongoing.Status
import com.google.android.gms.location.*
import kotlin.math.abs

object TrackerState {
    @Volatile var isWarmingUp = false; @Volatile var isRecording = false
    @Volatile var isPaused = false; @Volatile var isAutoPaused = false
    @Volatile var sport = SportType.SKI_XC; @Volatile var useKmh = false
    @Volatile var autoPauseEnabled = false; @Volatile var preloadedRoute: PreloadedRoute? = null
    @Volatile var gpsLocked = false; @Volatile var gpsAccuracyM = 999f
    @Volatile var curLat = Double.NaN; @Volatile var curLon = Double.NaN
    @Volatile var curBearing = 0f; @Volatile var curAltM = Double.NaN
    @Volatile var curHr = 0; @Volatile var curCad = 0; @Volatile var curSpeedMs = 0f
    @Volatile var distM = 0.0; @Volatile var activeMs = 0L; @Volatile var startMs = 0L
    @Volatile var ascentM = 0.0; @Volatile var descentM = 0.0
    @Volatile var startBat = -1
    val zoneSec = IntArray(5); val points = ArrayList<TrackPoint>()
    var onUpdate: (() -> Unit)? = null
}

class TrackerService : Service(), SensorEventListener {
    companion object {
        const val ACT_WARMUP = "W"; const val ACT_STOP_WARMUP = "SW"; const val ACT_START = "S"
        const val ACT_PAUSE = "P"; const val ACT_RESUME = "R"; const val ACT_FINISH = "F"
        fun send(ctx: Context, a: String) {
            val i = Intent(ctx, TrackerService::class.java).setAction(a)
            if (a == ACT_START && Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(i) else ctx.startService(i)
        }
    }
    private lateinit var fusedClient: FusedLocationProviderClient
    private lateinit var sMgr: SensorManager
    private var wakeLock: PowerManager.WakeLock? = null
    private val handler = Handler(Looper.getMainLooper())
    private var sensorsActive = false

    private var lastLoc: Location? = null; private var lastLocElapsedNs = 0L
    private var lastDopplerSpd = 0f; private var lastDopplerMs = 0L
    private var lastBaro = Double.NaN; private var baroRef = Double.NaN
    private var baroOff = 0.0; private var baroCal = false
    private val steps = ArrayDeque<Long>(); private val spds = ArrayDeque<Pair<Long, Double>>()
    private var lowSpdSec = 0; private var lastTick = 0L

    private val warmupTimeout = Runnable {
        if (!TrackerState.isRecording && TrackerState.isWarmingUp) stopAll()
    }

    private val locCb = object : LocationCallback() {
        override fun onLocationResult(res: LocationResult) {
            for (loc in res.locations) handleLocation(loc)
        }
    }

    private val tick = object : Runnable {
        override fun run() {
            if (!TrackerState.isRecording) return
            val now = System.currentTimeMillis(); val dt = (now - lastTick).coerceIn(200L, 3000L); lastTick = now
            if (lastLocElapsedNs > 0L && (SystemClock.elapsedRealtimeNanos() - lastLocElapsedNs) > 15_000_000_000L) {
                TrackerState.gpsLocked = false
            }
            while (steps.isNotEmpty() && now - steps.first() > 15000L) steps.removeFirst()
            TrackerState.curCad = if (steps.size >= 2) steps.size * 4 else 0

            // Оставляем минимум 2 точки в окне (пока не прошло >15 сек реального простоя)
            while (spds.size > 2 && now - spds.first().first > 10000L) spds.removeFirst()
            val freshSample = spds.isNotEmpty() && (now - spds.last().first) <= 15000L
            val winSpd = if (spds.size >= 2 && freshSample) {
                val dtS = (spds.last().first - spds.first().first) / 1000.0
                if (dtS > 0.5) ((spds.last().second - spds.first().second) / dtS).toFloat().coerceAtLeast(0f) else 0f
            } else 0f
            val doppSpd = if (now - lastDopplerMs <= 12000L) lastDopplerSpd else 0f
            TrackerState.curSpeedMs = if (winSpd >= 0.25f) winSpd else doppSpd

            if (TrackerState.autoPauseEnabled && !TrackerState.isPaused && TrackerState.gpsLocked) {
                if (TrackerState.curSpeedMs < 0.45f) { if (++lowSpdSec >= 5) TrackerState.isAutoPaused = true } else { lowSpdSec = 0; TrackerState.isAutoPaused = false }
            } else TrackerState.isAutoPaused = false
            if (!TrackerState.isPaused && !TrackerState.isAutoPaused) {
                TrackerState.activeMs += dt
                val z = HrZones.zoneOf(TrackerState.curHr); if (z in 1..5) TrackerState.zoneSec[z - 1] += (dt / 1000L).toInt().coerceAtLeast(1)
                val lat = if (TrackerState.gpsLocked) TrackerState.curLat else Double.NaN
                val lon = if (TrackerState.gpsLocked) TrackerState.curLon else Double.NaN
                val p = TrackPoint(now, lat, lon, TrackerState.curAltM, TrackerState.curHr, TrackerState.curCad, TrackerState.curSpeedMs, TrackerState.distM)
                synchronized(TrackerState.points) { TrackerState.points.add(p) }
                WorkoutStore.appendDraftPoint(this@TrackerService, p, TrackerState.activeMs, TrackerState.ascentM, TrackerState.descentM, TrackerState.zoneSec, TrackerState.startBat)
            }
            TrackerState.onUpdate?.invoke(); handler.postDelayed(this, 1000L)
        }
    }

    private fun readBat(): Int {
        val v = (getSystemService(BATTERY_SERVICE) as BatteryManager).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        return if (v in 1..100) v else -1
    }

    override fun onCreate() {
        super.onCreate()
        fusedClient = LocationServices.getFusedLocationProviderClient(this)
        sMgr = getSystemService(SENSOR_SERVICE) as SensorManager
    }

    override fun onBind(i: Intent?): IBinder? = null

    override fun onStartCommand(i: Intent?, f: Int, id: Int): Int {
        when (i?.action) {
            ACT_WARMUP -> {
                if (!TrackerState.isRecording) {
                    TrackerState.isWarmingUp = true
                    if (!sensorsActive) regSensors()
                    handler.removeCallbacks(warmupTimeout)
                    handler.postDelayed(warmupTimeout, 180_000L)
                }
                return START_NOT_STICKY
            }
            ACT_STOP_WARMUP -> {
                if (!TrackerState.isRecording) stopAll()
                return START_NOT_STICKY
            }
            ACT_START -> {
                beginRec()
                return START_STICKY
            }
            ACT_PAUSE -> { TrackerState.isPaused = true; TrackerState.onUpdate?.invoke() }
            ACT_RESUME -> { TrackerState.isPaused = false; TrackerState.isAutoPaused = false; lastTick = System.currentTimeMillis(); TrackerState.onUpdate?.invoke() }
            ACT_FINISH -> {
                finishRec()
                return START_NOT_STICKY
            }
        }
        return if (TrackerState.isRecording) START_STICKY else START_NOT_STICKY
    }

    private fun beginRec() {
        if (TrackerState.isRecording) return
        handler.removeCallbacks(warmupTimeout)
        startFg()
        wakeLock = (getSystemService(POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "SkiTracker::Rec").apply { acquire(6 * 3600_000L) }
        TrackerState.isRecording = true; TrackerState.isWarmingUp = false; TrackerState.isPaused = false; TrackerState.isAutoPaused = false
        TrackerState.startMs = System.currentTimeMillis(); TrackerState.activeMs = 0L; TrackerState.distM = 0.0
        TrackerState.ascentM = 0.0; TrackerState.descentM = 0.0; TrackerState.curSpeedMs = 0f; TrackerState.zoneSec.fill(0)
        TrackerState.startBat = readBat()
        synchronized(TrackerState.points) { TrackerState.points.clear() }
        // Не сбрасываем уже пойманные curLat/curLon и gpsLocked с прогрева
        lastLoc = null; baroCal = false; baroRef = Double.NaN
        steps.clear(); spds.clear(); lastDopplerSpd = 0f; lastDopplerMs = 0L; lowSpdSec = 0
        WorkoutStore.startDraft(this, TrackerState.sport, TrackerState.startMs, TrackerState.startBat)
        if (!sensorsActive) regSensors()
        lastTick = System.currentTimeMillis()
        handler.removeCallbacks(tick); handler.postDelayed(tick, 1000L); TrackerState.onUpdate?.invoke()
    }

    private fun finishRec() {
        handler.removeCallbacks(tick)
        val pts = synchronized(TrackerState.points) { TrackerState.points.toList() }
        val hrs = pts.map { it.hr }.filter { it > 0 }
        val s = WorkoutSummary(
            "w_${TrackerState.startMs}", TrackerState.startMs,
            (System.currentTimeMillis() - TrackerState.startMs).coerceAtLeast(TrackerState.activeMs),
            TrackerState.activeMs.coerceAtLeast(1000L), TrackerState.distM,
            if (hrs.isNotEmpty()) hrs.average().toInt() else 0, hrs.maxOrNull() ?: 0,
            TrackerState.ascentM, TrackerState.descentM, TrackerState.sport, false,
            TrackerState.zoneSec.copyOf(), TrackerState.startBat, readBat()
        )
        WorkoutStore.saveWorkout(this, s, pts); WorkoutStore.clearDraft(this)
        TrackerState.isRecording = false; TrackerState.isPaused = false; TrackerState.isAutoPaused = false
        stopAll()
        WatchTransfer.sendToPhone(this, s, false) { _, _ -> TrackerState.onUpdate?.invoke() }
        TrackerState.onUpdate?.invoke()
    }

    private fun stopAll() {
        handler.removeCallbacks(tick)
        handler.removeCallbacks(warmupTimeout)
        try { fusedClient.removeLocationUpdates(locCb) } catch (_: Exception) {}
        try { sMgr.unregisterListener(this) } catch (_: Exception) {}
        sensorsActive = false
        TrackerState.isWarmingUp = false
        wakeLock?.let { if (it.isHeld) it.release() }; wakeLock = null
        try { stopForeground(STOP_FOREGROUND_REMOVE) } catch (_: Exception) {}
        stopSelf()
    }

    override fun onDestroy() {
        handler.removeCallbacks(tick)
        handler.removeCallbacks(warmupTimeout)
        if (sensorsActive) {
            try { fusedClient.removeLocationUpdates(locCb) } catch (_: Exception) {}
            try { sMgr.unregisterListener(this) } catch (_: Exception) {}
            sensorsActive = false
        }
        wakeLock?.let { if (it.isHeld) it.release() }; wakeLock = null
        super.onDestroy()
    }

    private fun regSensors() {
        try { fusedClient.removeLocationUpdates(locCb) } catch (_: Exception) {}
        try { sMgr.unregisterListener(this) } catch (_: Exception) {}
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
            val req = LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, 1000L)
                .setMinUpdateIntervalMillis(500L)
                .setMinUpdateDistanceMeters(0f)
                .setWaitForAccurateLocation(false)
                .build()
            try { fusedClient.requestLocationUpdates(req, locCb, Looper.getMainLooper()) } catch (_: SecurityException) {}
        }
        if (checkSelfPermission(Manifest.permission.BODY_SENSORS) == PackageManager.PERMISSION_GRANTED) {
            sMgr.getDefaultSensor(Sensor.TYPE_HEART_RATE)?.let { sMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL) }
        }
        sMgr.getDefaultSensor(Sensor.TYPE_PRESSURE)?.let { sMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL) }
        if (checkSelfPermission(Manifest.permission.ACTIVITY_RECOGNITION) == PackageManager.PERMISSION_GRANTED) {
            sMgr.getDefaultSensor(Sensor.TYPE_STEP_DETECTOR)?.let { sMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL) }
        }
        sensorsActive = true
    }

    private fun startFg() {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(NotificationChannel("fg", "Запись", NotificationManager.IMPORTANCE_LOW))
        val pi = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val b = NotificationCompat.Builder(this, "fg").setSmallIcon(R.drawable.ic_launcher).setContentTitle(TrackerState.sport.title).setContentText("Идёт запись").setOngoing(true).setCategory(NotificationCompat.CATEGORY_WORKOUT).setContentIntent(pi)
        try { OngoingActivity.Builder(applicationContext, 42, b).setStaticIcon(R.drawable.ic_launcher).setTouchIntent(pi).setStatus(Status.Builder().addTemplate(TrackerState.sport.title).build()).build().apply(applicationContext) } catch (_: Exception) {}
        var t = 0
        if (Build.VERSION.SDK_INT >= 34) {
            if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) t = t or ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION
            if (checkSelfPermission(Manifest.permission.BODY_SENSORS) == PackageManager.PERMISSION_GRANTED || checkSelfPermission(Manifest.permission.ACTIVITY_RECOGNITION) == PackageManager.PERMISSION_GRANTED) t = t or ServiceInfo.FOREGROUND_SERVICE_TYPE_HEALTH
        }
        ServiceCompat.startForeground(this, 42, b.build(), t)
    }

    private fun handleLocation(loc: Location) {
        val ageNs = SystemClock.elapsedRealtimeNanos() - loc.elapsedRealtimeNanos
        if (ageNs > 15_000_000_000L) return
        TrackerState.gpsAccuracyM = if (loc.hasAccuracy()) loc.accuracy else 999f
        TrackerState.gpsLocked = true
        lastLocElapsedNs = loc.elapsedRealtimeNanos
        TrackerState.curLat = loc.latitude
        TrackerState.curLon = loc.longitude
        if (loc.hasBearing() && loc.speed > 0.8f) TrackerState.curBearing = loc.bearing
        if (loc.hasSpeed() && loc.speed >= 0f) {
            lastDopplerSpd = loc.speed
            lastDopplerMs = System.currentTimeMillis()
        }
        if (loc.hasAltitude()) {
            if (!baroCal && !lastBaro.isNaN()) { baroOff = loc.altitude - lastBaro; baroCal = true; baroRef = loc.altitude }
            if (lastBaro.isNaN()) TrackerState.curAltM = loc.altitude
        }
        if (TrackerState.isRecording && !TrackerState.isPaused) {
            val prev = lastLoc
            if (prev != null) {
                val d = prev.distanceTo(loc).toDouble()
                if (d >= 1.8) {
                    if (!TrackerState.isAutoPaused) {
                        TrackerState.distM += d
                        spds.addLast(System.currentTimeMillis() to TrackerState.distM)
                    }
                    lastLoc = loc
                }
            } else {
                lastLoc = loc
                spds.addLast(System.currentTimeMillis() to TrackerState.distM)
            }
        }
        TrackerState.onUpdate?.invoke()
    }

    override fun onSensorChanged(e: SensorEvent) {
        when (e.sensor.type) {
            Sensor.TYPE_HEART_RATE -> { val v = e.values[0].toInt(); if (v in 30..235) TrackerState.curHr = v }
            Sensor.TYPE_PRESSURE -> {
                val raw = SensorManager.getAltitude(SensorManager.PRESSURE_STANDARD_ATMOSPHERE, e.values[0]).toDouble()
                lastBaro = raw; val alt = if (baroCal) raw + baroOff else raw; TrackerState.curAltM = alt
                if (TrackerState.isRecording && !TrackerState.isPaused && !TrackerState.isAutoPaused) {
                    if (baroRef.isNaN()) baroRef = alt else if (abs(alt - baroRef) >= 2.5) {
                        if (alt > baroRef) TrackerState.ascentM += alt - baroRef else TrackerState.descentM += baroRef - alt
                        baroRef = alt
                    }
                }
            }
            Sensor.TYPE_STEP_DETECTOR -> if (TrackerState.isRecording && !TrackerState.isPaused) steps.addLast(System.currentTimeMillis())
        }
    }
    override fun onAccuracyChanged(s: Sensor?, a: Int) {}
}
""")

wf("app/src/main/java/com/skitracker/wear/MainActivity.kt", r"""package com.skitracker.wear

import android.Manifest
import android.animation.Animator
import android.animation.AnimatorListenerAdapter
import android.animation.ValueAnimator
import android.app.AlertDialog
import android.content.*
import android.content.pm.PackageManager
import android.graphics.*
import android.os.*
import android.view.*
import android.view.animation.DecelerateInterpolator
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.wear.ambient.AmbientLifecycleObserver
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.*

class MainActivity : ComponentActivity() {
    private enum class Scr { SPORTS, HIST, GO, CFG, DETAIL, REC }
    private var scr = Scr.SPORTS
    private var wPage = 1   // 0=Пауза, 1=Цифры, 2=Карта
    private var wSub = 0    // 0=Главный, 1=Доп. метрики
    private var hSub = 0    // 0=Трек, 1=Метрики

    private var workouts = emptyList<WorkoutSummary>()
    private var routes = emptyList<PreloadedRoute>()
    private var selW: WorkoutSummary? = null
    private var selPts = emptyList<TrackPoint>()
    private var delUntil = 0L

    private val zooms = floatArrayOf(80f, 150f, 250f, 500f, 1000f, 2000f)
    private var zIdx = 2
    private var amb = false
    private var lastAmbMap = 0L
    private var bat = 100
    private var lastBat = 0L

    private lateinit var view: UIView
    private lateinit var ambObs: AmbientLifecycleObserver
    private val tFmt = SimpleDateFormat("HH:mm", Locale.getDefault())
    private val dFmt = SimpleDateFormat("d MMM", Locale("ru"))

    private val ambCb = object : AmbientLifecycleObserver.AmbientLifecycleCallback {
        override fun onEnterAmbient(d: AmbientLifecycleObserver.AmbientDetails) {
            amb = true; lastAmbMap = System.currentTimeMillis()
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            view.invalidate()
        }
        override fun onUpdateAmbient() { lastAmbMap = System.currentTimeMillis(); view.invalidate() }
        override fun onExitAmbient() { amb = false; view.invalidate() }
    }

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        ambObs = AmbientLifecycleObserver(this, mainExecutor, ambCb); lifecycle.addObserver(ambObs)
        view = UIView(this); setContentView(view)
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                when (scr) {
                    Scr.REC -> view.goToPage(0)
                    Scr.CFG -> { scr = Scr.GO; view.resetOffsets(); view.invalidate() }
                    Scr.GO -> { TrackerService.send(this@MainActivity, TrackerService.ACT_STOP_WARMUP); scr = Scr.SPORTS; view.resetOffsets(); view.invalidate() }
                    Scr.DETAIL -> { scr = Scr.HIST; view.resetOffsets(); view.invalidate() }
                    Scr.HIST -> { scr = Scr.SPORTS; view.resetOffsets(); view.invalidate() }
                    Scr.SPORTS -> finish()
                }
            }
        })
        TrackerState.onUpdate = {
            runOnUiThread {
                if (TrackerState.isRecording && scr != Scr.REC) { scr = Scr.REC; view.resetOffsets() }
                if (amb && scr == Scr.REC && wPage == 2) {
                    val now = System.currentTimeMillis()
                    if (now - lastAmbMap >= 10_000L) { lastAmbMap = now; view.invalidate() }
                } else view.invalidate()
            }
        }
        reqPerms(); reload()
        if (TrackerState.isRecording) scr = Scr.REC
        else if (WorkoutStore.hasDraft(this)) recoverDialog()
    }

    override fun onStart() {
        super.onStart()
        if (!TrackerState.isRecording && (scr == Scr.GO || scr == Scr.CFG)) {
            TrackerService.send(this, TrackerService.ACT_WARMUP)
        }
    }

    override fun onResume() { super.onResume(); reload(); if (TrackerState.isRecording) scr = Scr.REC; view.requestFocus(); view.invalidate() }

    override fun onStop() {
        // Гасим прогрев GPS и пульса мгновенно при уходе на циферблат, если запись не идёт
        if (!TrackerState.isRecording && TrackerState.isWarmingUp) {
            TrackerService.send(this, TrackerService.ACT_STOP_WARMUP)
        }
        super.onStop()
    }

    override fun onDestroy() {
        TrackerState.onUpdate = null
        if (!TrackerState.isRecording && TrackerState.isWarmingUp) TrackerService.send(this, TrackerService.ACT_STOP_WARMUP)
        super.onDestroy()
    }

    override fun onKeyDown(k: Int, e: KeyEvent?): Boolean {
        if (k == KeyEvent.KEYCODE_STEM_1 && scr == Scr.REC) { view.goToPage(if (wPage == 2) 1 else 2); return true }
        return super.onKeyDown(k, e)
    }

    private fun reload() {
        workouts = WorkoutStore.listWorkouts(this)
        routes = WorkoutStore.listRoutes(this)
        selW?.let { c -> selW = workouts.firstOrNull { it.id == c.id } }
    }
    private fun reqPerms() {
        val ps = arrayListOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.BODY_SENSORS, Manifest.permission.ACTIVITY_RECOGNITION)
        if (Build.VERSION.SDK_INT >= 33) ps.add(Manifest.permission.POST_NOTIFICATIONS)
        val miss = ps.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
        if (miss.isNotEmpty()) requestPermissions(miss.toTypedArray(), 200)
    }
    private fun recoverDialog() = AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_NoActionBar)
        .setTitle("Прерванная запись").setMessage("Сохранить тренировку в историю?")
        .setPositiveButton("Сохранить") { _, _ -> WorkoutStore.recoverDraft(this); reload(); view.invalidate() }
        .setNegativeButton("Удалить") { _, _ -> WorkoutStore.clearDraft(this) }.show()
    private fun batPct(): Int {
        val now = System.currentTimeMillis()
        if (now - lastBat > 30_000L) { lastBat = now; val v = (getSystemService(BATTERY_SERVICE) as BatteryManager).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY); if (v in 1..100) bat = v }
        return bat
    }
    private fun fDur(ms: Long): String { val s = (ms / 1000L).coerceAtLeast(0L); return if (s >= 3600) String.format(Locale.US, "%d:%02d:%02d", s / 3600, (s % 3600) / 60, s % 60) else String.format(Locale.US, "%02d:%02d", s / 60, s % 60) }
    private fun fKm(m: Double) = String.format(Locale.US, "%.2f", m / 1000.0)
    private fun fPace(spd: Float, kmh: Boolean) = if (spd < 0.25f) (if (kmh) "0.0" else "--:--") else if (kmh) String.format(Locale.US, "%.1f", spd * 3.6f) else (1000f / spd).roundToInt().coerceAtMost(3599).let { String.format(Locale.US, "%d:%02d", it / 60, it % 60) }
    private fun avgSpd(d: Double, t: Long) = if (t < 2000L || d < 5.0) 0f else (d / (t / 1000.0)).toFloat()

    private inner class UIView(ctx: Context) : View(ctx) {
        private val pf = Paint(Paint.ANTI_ALIAS_FLAG)
        private val ps = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE; strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
        private val pt = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD) }
        private val pu = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL) }
        private val arc = RectF(); private val stopR = RectF(); private val stopRingR = RectF(); private val pauseR = RectF(); private val goR = RectF(); private val gearR = RectF()
        private val rows = Array(5) { RectF() }; private val pth = Path()
        private val stopRingPath = Path(); private val stopProgPath = Path(); private val stopMeasure = PathMeasure()

        private val slop = ViewConfiguration.get(ctx).scaledTouchSlop.toFloat().coerceAtLeast(14f)
        private val uiHandler = Handler(Looper.getMainLooper())
        private var vt: VelocityTracker? = null
        private var anim: ValueAnimator? = null
        private var pendingCommit: (() -> Unit)? = null
        private var downX = 0f; private var downY = 0f; private var lastY = 0f
        private var dragAxis = 0
        private var dragX = 0f; private var dragY = 0f
        private var sportScrollY = 0f; private var histScrollY = 0f
        private var rotaryAccum = 0f
        private var holdingStop = false
        private var stopHoldStartMs = 0L
        private val stopHoldDurMs = 650L
        private var longPressFired = false

        private val stopHoldRun = Runnable {
            if (holdingStop && scr == Scr.REC && wPage == 0) {
                longPressFired = true; holdingStop = false
                performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
                TrackerService.send(this@MainActivity, TrackerService.ACT_FINISH)
                reload(); scr = Scr.HIST; histScrollY = 0f; resetOffsets()
                Toast.makeText(this@MainActivity, "Сохранено, отправка .fit", Toast.LENGTH_SHORT).show()
                invalidate()
            }
        }

        init { isFocusable = true; isFocusableInTouchMode = true }

        fun resetOffsets() {
            pendingCommit = null; anim?.cancel(); anim = null
            dragX = 0f; dragY = 0f; dragAxis = 0
        }

        private fun cancelAndCommitAnim() {
            val c = pendingCommit; pendingCommit = null
            anim?.cancel(); anim = null
            c?.invoke()
        }

        fun goToPage(target: Int) {
            if (target == wPage || target !in 0..2) return
            cancelAndCommitAnim()
            val dir = if (target > wPage) -width.toFloat() else width.toFloat()
            animateDragX(dragX, dir) { wPage = target; wSub = 0; dragX = 0f; invalidate() }
        }

        private fun animateDragX(from: Float, to: Float, onEnd: () -> Unit) {
            anim?.cancel(); pendingCommit = onEnd
            var cancelled = false
            anim = ValueAnimator.ofFloat(from, to).apply {
                duration = 190L; interpolator = DecelerateInterpolator()
                addUpdateListener { dragX = it.animatedValue as Float; invalidate() }
                addListener(object : AnimatorListenerAdapter() {
                    override fun onAnimationCancel(animation: Animator) { cancelled = true }
                    override fun onAnimationEnd(animation: Animator) {
                        if (!cancelled) { val c = pendingCommit; pendingCommit = null; c?.invoke() }
                    }
                })
                start()
            }
        }

        private fun animateDragY(from: Float, to: Float, onEnd: () -> Unit) {
            anim?.cancel(); pendingCommit = onEnd
            var cancelled = false
            anim = ValueAnimator.ofFloat(from, to).apply {
                duration = 190L; interpolator = DecelerateInterpolator()
                addUpdateListener { dragY = it.animatedValue as Float; invalidate() }
                addListener(object : AnimatorListenerAdapter() {
                    override fun onAnimationCancel(animation: Animator) { cancelled = true }
                    override fun onAnimationEnd(animation: Animator) {
                        if (!cancelled) { val c = pendingCommit; pendingCommit = null; c?.invoke() }
                    }
                })
                start()
            }
        }

        private fun animateScroll(isSport: Boolean, targetY: Float) {
            pendingCommit = null; anim?.cancel()
            val start = if (isSport) sportScrollY else histScrollY
            anim = ValueAnimator.ofFloat(start, targetY).apply {
                duration = 200L; interpolator = DecelerateInterpolator()
                addUpdateListener {
                    val v = it.animatedValue as Float
                    if (isSport) sportScrollY = v else histScrollY = v
                    invalidate()
                }
                start()
            }
        }

        private fun maxSportScroll(s: Float): Float = (5 * s * 0.174f - s * 0.56f).coerceAtLeast(10f)
        private fun maxHistScroll(s: Float): Float = max(0f, workouts.size * s * 0.25f - s * 0.56f)

        override fun onTouchEvent(e: MotionEvent): Boolean {
            if (vt == null) vt = VelocityTracker.obtain()
            vt?.addMovement(e)

            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    cancelAndCommitAnim()
                    downX = e.x; downY = e.y; lastY = e.y
                    dragAxis = 0; longPressFired = false; holdingStop = false
                    if (scr == Scr.REC && wPage == 0 && stopR.contains(e.x, e.y)) {
                        holdingStop = true
                        stopHoldStartMs = SystemClock.uptimeMillis()
                        uiHandler.postDelayed(stopHoldRun, stopHoldDurMs)
                        invalidate()
                    }
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.x - downX; val dy = e.y - downY
                    if (dragAxis == 0) {
                        if (hypot(dx, dy) > slop) {
                            uiHandler.removeCallbacks(stopHoldRun); holdingStop = false
                            dragAxis = if (abs(dx) >= abs(dy)) 1 else 2
                        } else return true
                    }
                    if (dragAxis == 1) {
                        dragX = dx
                        if ((scr == Scr.SPORTS && dx > 0) || (scr == Scr.HIST && dx < 0) ||
                            (scr == Scr.REC && wPage == 0 && dx > 0) || (scr == Scr.REC && wPage == 2 && dx < 0)
                        ) dragX = dx * 0.3f
                        invalidate()
                    } else if (dragAxis == 2) {
                        val step = lastY - e.y; lastY = e.y
                        val s = min(width, height).toFloat()
                        when (scr) {
                            Scr.SPORTS -> sportScrollY = (sportScrollY + step).coerceIn(-s * 0.10f, maxSportScroll(s) + s * 0.10f)
                            Scr.HIST -> histScrollY = (histScrollY + step).coerceIn(-s * 0.10f, maxHistScroll(s) + s * 0.10f)
                            else -> {
                                dragY = dy
                                if ((scr == Scr.GO && dy > 0) || (scr == Scr.CFG && dy < 0) ||
                                    (scr == Scr.DETAIL && hSub == 0 && dy > 0) || (scr == Scr.DETAIL && hSub == 1 && dy < 0) ||
                                    (scr == Scr.REC && wPage == 1 && wSub == 0 && dy > 0) ||
                                    (scr == Scr.REC && wPage == 1 && wSub == 1 && dy < 0) ||
                                    (scr == Scr.REC && wPage != 1)
                                ) dragY = dy * 0.25f
                            }
                        }
                        invalidate()
                    }
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    uiHandler.removeCallbacks(stopHoldRun)
                    val wasHolding = holdingStop; holdingStop = false
                    vt?.computeCurrentVelocity(1000)
                    val vx = vt?.xVelocity ?: 0f; val vy = vt?.yVelocity ?: 0f
                    vt?.recycle(); vt = null

                    if (e.actionMasked == MotionEvent.ACTION_UP && dragAxis == 0 && !longPressFired) tap(e.x, e.y)
                    else if (dragAxis == 1) finishHorizDrag(vx)
                    else if (dragAxis == 2) finishVertDrag(vy)
                    else if (wasHolding) invalidate()
                    dragAxis = 0
                }
            }
            return true
        }

        private fun finishHorizDrag(vx: Float) {
            val th = width * 0.22f
            val goLeft = dragX < -th || vx < -550f
            val goRight = dragX > th || vx > 550f
            when (scr) {
                Scr.SPORTS -> if (goLeft) animateDragX(dragX, -width.toFloat()) { reload(); scr = Scr.HIST; dragX = 0f; invalidate() }
                              else animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                Scr.HIST -> if (goRight) animateDragX(dragX, width.toFloat()) { scr = Scr.SPORTS; dragX = 0f; invalidate() }
                            else animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                Scr.GO -> if (goRight) animateDragX(dragX, width.toFloat()) { TrackerService.send(this@MainActivity, TrackerService.ACT_STOP_WARMUP); scr = Scr.SPORTS; dragX = 0f; invalidate() }
                          else animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                Scr.CFG -> if (goRight) animateDragX(dragX, width.toFloat()) { scr = Scr.GO; dragX = 0f; invalidate() }
                           else animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                Scr.DETAIL -> if (goRight) animateDragX(dragX, width.toFloat()) { scr = Scr.HIST; dragX = 0f; invalidate() }
                              else animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                Scr.REC -> when {
                    goLeft && wPage < 2 -> animateDragX(dragX, -width.toFloat()) { wPage++; wSub = 0; dragX = 0f; invalidate() }
                    goRight && wPage > 0 -> animateDragX(dragX, width.toFloat()) { wPage--; wSub = 0; dragX = 0f; invalidate() }
                    else -> animateDragX(dragX, 0f) { dragX = 0f; invalidate() }
                }
            }
        }

        private fun finishVertDrag(vy: Float) {
            val s = min(width, height).toFloat()
            val th = height * 0.22f
            val goDown = dragY < -th || vy < -550f
            val goUp = dragY > th || vy > 550f
            when (scr) {
                Scr.SPORTS -> animateScroll(true, (sportScrollY - vy * 0.14f).coerceIn(0f, maxSportScroll(s)))
                Scr.HIST -> animateScroll(false, (histScrollY - vy * 0.14f).coerceIn(0f, maxHistScroll(s)))
                Scr.GO -> if (goDown) animateDragY(dragY, -height.toFloat()) { scr = Scr.CFG; dragY = 0f; invalidate() } else animateDragY(dragY, 0f) { dragY = 0f; invalidate() }
                Scr.CFG -> if (goUp) animateDragY(dragY, height.toFloat()) { scr = Scr.GO; dragY = 0f; invalidate() } else animateDragY(dragY, 0f) { dragY = 0f; invalidate() }
                Scr.DETAIL -> when {
                    goDown && hSub == 0 -> animateDragY(dragY, -height.toFloat()) { hSub = 1; dragY = 0f; invalidate() }
                    goUp && hSub == 1 -> animateDragY(dragY, height.toFloat()) { hSub = 0; dragY = 0f; invalidate() }
                    else -> animateDragY(dragY, 0f) { dragY = 0f; invalidate() }
                }
                Scr.REC -> if (wPage == 1) when {
                    goDown && wSub == 0 -> animateDragY(dragY, -height.toFloat()) { wSub = 1; dragY = 0f; invalidate() }
                    goUp && wSub == 1 -> animateDragY(dragY, height.toFloat()) { wSub = 0; dragY = 0f; invalidate() }
                    else -> animateDragY(dragY, 0f) { dragY = 0f; invalidate() }
                } else animateDragY(dragY, 0f) { dragY = 0f; invalidate() }
            }
        }

        override fun onGenericMotionEvent(e: MotionEvent): Boolean {
            if (e.action == MotionEvent.ACTION_SCROLL && e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
                val d = -e.getAxisValue(MotionEvent.AXIS_SCROLL)
                val s = min(width, height).toFloat()
                when {
                    scr == Scr.SPORTS -> { sportScrollY = (sportScrollY + d * s * 0.14f).coerceIn(0f, maxSportScroll(s)); invalidate() }
                    scr == Scr.HIST -> { histScrollY = (histScrollY + d * s * 0.18f).coerceIn(0f, maxHistScroll(s)); invalidate() }
                    scr == Scr.REC && wPage == 2 -> {
                        rotaryAccum += d
                        if (abs(rotaryAccum) >= 0.45f) {
                            val dir = if (rotaryAccum > 0) 1 else -1; rotaryAccum = 0f
                            performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                            zIdx = (zIdx + dir).coerceIn(0, zooms.lastIndex); invalidate()
                        }
                    }
                    else -> {
                        if (anim?.isRunning == true) return true
                        rotaryAccum += d
                        if (abs(rotaryAccum) >= 0.45f) {
                            val dir = if (rotaryAccum > 0) 1 else -1; rotaryAccum = 0f
                            when {
                                scr == Scr.REC && wPage == 1 && dir > 0 && wSub == 0 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, -height.toFloat()) { wSub = 1; dragY = 0f; invalidate() }
                                }
                                scr == Scr.REC && wPage == 1 && dir < 0 && wSub == 1 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, height.toFloat()) { wSub = 0; dragY = 0f; invalidate() }
                                }
                                scr == Scr.GO && dir > 0 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, -height.toFloat()) { scr = Scr.CFG; dragY = 0f; invalidate() }
                                }
                                scr == Scr.CFG && dir < 0 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, height.toFloat()) { scr = Scr.GO; dragY = 0f; invalidate() }
                                }
                                scr == Scr.DETAIL && dir > 0 && hSub == 0 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, -height.toFloat()) { hSub = 1; dragY = 0f; invalidate() }
                                }
                                scr == Scr.DETAIL && dir < 0 && hSub == 1 -> {
                                    performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                                    animateDragY(0f, height.toFloat()) { hSub = 0; dragY = 0f; invalidate() }
                                }
                            }
                        }
                    }
                }
                return true
            }
            return super.onGenericMotionEvent(e)
        }

        private fun tap(x: Float, y: Float) {
            val s = min(width, height).toFloat()
            when (scr) {
                Scr.SPORTS -> SportType.values().forEachIndexed { i, sp ->
                    if (y < s * 0.87f && rows[i].contains(x, y)) {
                        TrackerState.sport = sp; TrackerState.useKmh = sp.defaultKmh
                        reload(); scr = Scr.GO; resetOffsets(); reqPerms()
                        TrackerService.send(this@MainActivity, TrackerService.ACT_WARMUP); invalidate(); return
                    }
                }
                Scr.HIST -> {
                    val rh = s * 0.21f; val gap = s * 0.04f
                    val relY = y + histScrollY - s * 0.27f
                    if (y < s * 0.87f && relY >= 0f && abs(x - width / 2f) <= s * 0.38f) {
                        val idx = (relY / (rh + gap)).toInt()
                        if ((relY % (rh + gap)) <= rh && idx in workouts.indices) {
                            selW = workouts[idx]; selPts = WorkoutStore.loadPoints(this@MainActivity, workouts[idx].id)
                            hSub = 0; delUntil = 0L; scr = Scr.DETAIL; resetOffsets(); invalidate(); return
                        }
                    }
                }
                Scr.GO -> if (goR.contains(x, y)) { wPage = 1; wSub = 0; scr = Scr.REC; resetOffsets(); TrackerService.send(this@MainActivity, TrackerService.ACT_START); invalidate() }
                          else if (gearR.contains(x, y)) { animateDragY(0f, -height.toFloat()) { scr = Scr.CFG; dragY = 0f; invalidate() } }
                Scr.CFG -> {
                    if (rows[0].contains(x, y)) {
                        reload()
                        if (routes.isEmpty() && TrackerState.preloadedRoute == null) Toast.makeText(this@MainActivity, "Нет .gpx с телефона", Toast.LENGTH_SHORT).show()
                        else {
                            val cid = TrackerState.preloadedRoute?.id; val ci = routes.indexOfFirst { it.id == cid }
                            TrackerState.preloadedRoute = when { cid == null && routes.isNotEmpty() -> routes[0]; ci in 0 until routes.lastIndex -> routes[ci + 1]; else -> null }
                        }
                    } else if (rows[1].contains(x, y)) TrackerState.autoPauseEnabled = !TrackerState.autoPauseEnabled
                    else if (rows[2].contains(x, y)) TrackerState.useKmh = !TrackerState.useKmh
                    invalidate()
                }
                Scr.DETAIL -> {
                    val w = selW ?: return
                    if (hSub == 0) { animateDragY(0f, -height.toFloat()) { hSub = 1; dragY = 0f; invalidate() }; return }
                    when {
                        rows[0].contains(x, y) -> WorkoutStore.routeFromWorkout(this@MainActivity, w)?.let { TrackerState.preloadedRoute = it; Toast.makeText(this@MainActivity, "На карте", Toast.LENGTH_SHORT).show() } ?: Toast.makeText(this@MainActivity, "Нет GPS", Toast.LENGTH_SHORT).show()
                        rows[1].contains(x, y) -> { Toast.makeText(this@MainActivity, "Отправка .fit...", Toast.LENGTH_SHORT).show(); WatchTransfer.sendToPhone(this@MainActivity, w, false) { ok, m -> runOnUiThread { reload(); Toast.makeText(this@MainActivity, m, Toast.LENGTH_SHORT).show(); if (ok) invalidate() } } }
                        rows[2].contains(x, y) -> { Toast.makeText(this@MainActivity, "Отправка .gpx...", Toast.LENGTH_SHORT).show(); WatchTransfer.sendToPhone(this@MainActivity, w, true) { _, m -> runOnUiThread { Toast.makeText(this@MainActivity, m, Toast.LENGTH_SHORT).show() } } }
                        rows[3].contains(x, y) -> {
                            val now = System.currentTimeMillis()
                            if (now < delUntil) { WorkoutStore.deleteWorkout(this@MainActivity, w.id); reload(); scr = Scr.HIST; resetOffsets(); Toast.makeText(this@MainActivity, "Удалено", Toast.LENGTH_SHORT).show() }
                            else { delUntil = now + 3500L; Toast.makeText(this@MainActivity, "Нажмите ещё раз", Toast.LENGTH_SHORT).show() }
                            invalidate()
                        }
                    }
                }
                Scr.REC -> when (wPage) {
                    0 -> {
                        if (pauseR.contains(x, y)) { TrackerService.send(this@MainActivity, if (TrackerState.isPaused) TrackerService.ACT_RESUME else TrackerService.ACT_PAUSE); invalidate() }
                        else if (stopR.contains(x, y)) Toast.makeText(this@MainActivity, "Удерживайте Стоп", Toast.LENGTH_SHORT).show()
                    }
                    // Один тап по нижней зоне темпа/скорости переключает мин/км <-> км/ч
                    1 -> if (wSub == 0 && y in (s * 0.59f)..(s * 0.84f)) {
                        TrackerState.useKmh = !TrackerState.useKmh
                        performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                        invalidate()
                    }
                    // Один тап по верхнему темпу/скорости на карте тоже переключает мин/км <-> км/ч
                    2 -> if (y < s * 0.28f) {
                        TrackerState.useKmh = !TrackerState.useKmh
                        performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK)
                        invalidate()
                    }
                }
            }
        }

        override fun onDraw(c: Canvas) {
            c.drawColor(Color.BLACK)
            val s = min(width, height).toFloat(); val cx = width / 2f; val cy = height / 2f
            val wf = width.toFloat(); val hf = height.toFloat()

            if (abs(dragX) > 0.5f) {
                c.save(); c.translate(dragX, 0f); drawCur(c, cx, cy, s); c.restore()
                if (dragX < 0) {
                    c.save(); c.translate(dragX + wf, 0f)
                    when {
                        scr == Scr.SPORTS -> dHist(c, cx, cy, s)
                        scr == Scr.REC && wPage == 0 -> dMain(c, cx, cy, s)
                        scr == Scr.REC && wPage == 1 -> dMap(c, cx, cy, s)
                    }; c.restore()
                } else {
                    c.save(); c.translate(dragX - wf, 0f)
                    when {
                        scr == Scr.HIST -> dSports(c, cx, cy, s)
                        scr == Scr.GO || scr == Scr.CFG -> dSports(c, cx, cy, s)
                        scr == Scr.DETAIL -> dHist(c, cx, cy, s)
                        scr == Scr.REC && wPage == 1 -> dPause(c, cx, cy, s)
                        scr == Scr.REC && wPage == 2 -> dMain(c, cx, cy, s)
                    }; c.restore()
                }
                return
            }

            if (abs(dragY) > 0.5f) {
                c.save(); c.translate(0f, dragY); drawCur(c, cx, cy, s); c.restore()
                if (dragY < 0) {
                    c.save(); c.translate(0f, dragY + hf)
                    when {
                        scr == Scr.GO -> dCfg(c, cx, cy, s)
                        scr == Scr.DETAIL && hSub == 0 -> dDetLow(c, cx, cy, s)
                        scr == Scr.REC && wPage == 1 && wSub == 0 -> dExt(c, cx, cy, s)
                    }; c.restore()
                } else {
                    c.save(); c.translate(0f, dragY - hf)
                    when {
                        scr == Scr.CFG -> dGo(c, cx, cy, s)
                        scr == Scr.DETAIL && hSub == 1 -> dDetTop(c, cx, cy, s)
                        scr == Scr.REC && wPage == 1 && wSub == 1 -> dMain(c, cx, cy, s)
                    }; c.restore()
                }
                return
            }

            drawCur(c, cx, cy, s)
        }

        private fun drawCur(c: Canvas, cx: Float, cy: Float, s: Float) {
            when (scr) {
                Scr.SPORTS -> dSports(c, cx, cy, s); Scr.HIST -> dHist(c, cx, cy, s)
                Scr.GO -> dGo(c, cx, cy, s); Scr.CFG -> dCfg(c, cx, cy, s)
                Scr.DETAIL -> if (hSub == 0) dDetTop(c, cx, cy, s) else dDetLow(c, cx, cy, s)
                Scr.REC -> when (wPage) { 0 -> dPause(c, cx, cy, s); 1 -> if (wSub == 0 || amb) dMain(c, cx, cy, s) else dExt(c, cx, cy, s); 2 -> dMap(c, cx, cy, s) }
            }
        }

        private fun drawBottomFade(c: Canvas, s: Float) {
            pf.shader = LinearGradient(0f, s * 0.80f, 0f, s, 0x00000000, 0xFF000000.toInt(), Shader.TileMode.CLAMP)
            c.drawRect(0f, s * 0.80f, width.toFloat(), height.toFloat(), pf)
            pf.shader = null
        }

        private fun drawSportIcon(c: Canvas, sp: SportType, x: Float, y: Float, r: Float) {
            ps.color = Color.WHITE; ps.strokeWidth = r * 0.22f
            pf.color = Color.WHITE
            when (sp) {
                SportType.SKI_XC -> {
                    c.drawCircle(x + r * 0.2f, y - r * 0.42f, r * 0.17f, pf)
                    pth.reset(); pth.moveTo(x - r * 0.25f, y - r * 0.05f); pth.lineTo(x + r * 0.18f, y - r * 0.16f); pth.lineTo(x + r * 0.35f, y + r * 0.2f); c.drawPath(pth, ps)
                    c.drawLine(x - r * 0.52f, y + r * 0.48f, x + r * 0.55f, y + r * 0.32f, ps)
                }
                SportType.KAYAK -> {
                    pth.reset(); pth.moveTo(x - r * 0.6f, y + r * 0.22f); pth.quadTo(x, y + r * 0.62f, x + r * 0.6f, y + r * 0.22f); c.drawPath(pth, ps)
                    c.drawLine(x - r * 0.38f, y - r * 0.38f, x + r * 0.38f, y + r * 0.38f, ps)
                    c.drawCircle(x - r * 0.40f, y - r * 0.40f, r * 0.13f, pf)
                    c.drawCircle(x + r * 0.40f, y + r * 0.40f, r * 0.13f, pf)
                }
                SportType.RUN -> {
                    c.drawCircle(x + r * 0.2f, y - r * 0.45f, r * 0.16f, pf)
                    pth.reset(); pth.moveTo(x - r * 0.3f, y - r * 0.05f); pth.lineTo(x + r * 0.15f, y - r * 0.18f); pth.lineTo(x + r * 0.42f, y + r * 0.08f)
                    pth.moveTo(x + r * 0.05f, y - r * 0.12f); pth.lineTo(x - r * 0.15f, y + r * 0.25f); pth.lineTo(x - r * 0.45f, y + r * 0.48f)
                    pth.moveTo(x - r * 0.15f, y + r * 0.25f); pth.lineTo(x + r * 0.22f, y + r * 0.35f); pth.lineTo(x + r * 0.12f, y + r * 0.60f)
                    c.drawPath(pth, ps)
                }
                SportType.HIKE -> {
                    pth.reset(); pth.moveTo(x - r * 0.58f, y + r * 0.42f); pth.lineTo(x - r * 0.12f, y - r * 0.42f); pth.lineTo(x + r * 0.18f, y + r * 0.08f)
                    pth.lineTo(x + r * 0.35f, y - r * 0.20f); pth.lineTo(x + r * 0.60f, y + r * 0.42f); c.drawPath(pth, ps)
                }
                SportType.OTHER -> {
                    c.drawCircle(x, y + r * 0.08f, r * 0.46f, ps)
                    c.drawLine(x - r * 0.18f, y - r * 0.54f, x + r * 0.18f, y - r * 0.54f, ps)
                    c.drawLine(x, y + r * 0.08f, x, y - r * 0.18f, ps)
                    c.drawLine(x, y + r * 0.08f, x + r * 0.20f, y + r * 0.18f, ps)
                }
            }
        }

        private fun hDots(c: Canvas, cx: Float, y: Float, n: Int, act: Int, s: Float) {
            val st = s * 0.044f; val x0 = cx - (n - 1) * st / 2f
            for (i in 0 until n) { pf.color = if (i == act) (if (amb) 0xFF6B7280.toInt() else 0xFFF8FAFC.toInt()) else 0xFF3F4752.toInt(); c.drawCircle(x0 + i * st, y, if (i == act) s * 0.013f else s * 0.01f, pf) }
        }
        private fun vDots(c: Canvas, cx: Float, cy: Float, rOff: Float, act: Int, s: Float) {
            if (amb) return; val st = s * 0.045f
            for (i in 0..1) { pf.color = if (i == act) 0xFFF8FAFC.toInt() else 0xFF4B5563.toInt(); c.drawCircle(cx + rOff, cy - st / 2f + i * st, if (i == act) s * 0.012f else s * 0.009f, pf) }
        }

        private fun dSports(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.048f; c.drawText(tFmt.format(Date()), cx, s * 0.12f - sportScrollY, pu)
            pt.color = Color.WHITE; pt.textSize = s * 0.058f; c.drawText("Тренировки", cx, s * 0.20f - sportScrollY, pt)
            val ts = SportType.values(); val rh = s * 0.148f; val gap = s * 0.026f
            for (i in ts.indices) {
                val top = s * 0.24f + i * (rh + gap) - sportScrollY
                val centerDist = abs(top + rh / 2f - cy) / (s * 0.55f)
                val hw = s * (0.39f - (centerDist * 0.06f).coerceAtMost(0.08f))
                rows[i].set(cx - hw, top, cx + hw, top + rh)
                if (top + rh < -20f || top > s + 20f) continue
                pf.color = 0xFF1F242D.toInt(); c.drawRoundRect(rows[i], rh / 2f, rh / 2f, pf)
                val bx = rows[i].left + rh * 0.52f; val by = rows[i].centerY(); val br = rh * 0.34f
                pf.color = when (ts[i]) {
                    SportType.KAYAK -> 0xFF2563EB.toInt()
                    SportType.OTHER -> 0xFF475569.toInt()
                    else -> 0xFF16A34A.toInt()
                }
                c.drawCircle(bx, by, br, pf)
                drawSportIcon(c, ts[i], bx, by, br * 0.85f)
                pt.color = 0xFFF8FAFC.toInt(); pt.textSize = s * 0.052f; pt.textAlign = Paint.Align.LEFT
                c.drawText(ts[i].title, rows[i].left + rh * 0.98f, by + s * 0.018f, pt)
            }
            pt.textAlign = Paint.Align.CENTER
            drawBottomFade(c, s)
            hDots(c, cx, s * 0.92f, 2, 0, s)
        }

        private fun dHist(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.048f; c.drawText(tFmt.format(Date()), cx, s * 0.12f - histScrollY, pu)
            pt.color = Color.WHITE; pt.textSize = s * 0.058f; c.drawText("Записи (${workouts.size})", cx, s * 0.21f - histScrollY, pt)
            if (workouts.isEmpty()) { pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.054f; c.drawText("Пока нет записей", cx, cy, pu) }
            else {
                val rh = s * 0.21f; val gap = s * 0.04f
                workouts.forEachIndexed { i, w ->
                    val top = s * 0.27f + i * (rh + gap) - histScrollY
                    if (top + rh < -20f || top > s + 20f) return@forEachIndexed
                    val r = RectF(cx - s * 0.38f, top, cx + s * 0.38f, top + rh)
                    pf.color = 0xFF1F242D.toInt(); c.drawRoundRect(r, rh * 0.42f, rh * 0.42f, pf)
                    pt.textAlign = Paint.Align.LEFT; pu.textAlign = Paint.Align.LEFT
                    pt.color = Color.WHITE; pt.textSize = s * 0.048f; c.drawText("${dFmt.format(Date(w.startMs))} · ${w.sport.title}", r.left + s * 0.06f, top + rh * 0.42f, pt)
                    pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.045f; c.drawText("${fKm(w.distM)} км · ${fDur(w.activeMs)}", r.left + s * 0.06f, top + rh * 0.78f, pu)
                    pf.color = if (w.synced) 0xFF22C55E.toInt() else 0xFFF59E0B.toInt(); c.drawCircle(r.right - s * 0.06f, r.centerY(), s * 0.018f, pf)
                }
                pt.textAlign = Paint.Align.CENTER; pu.textAlign = Paint.Align.CENTER
            }
            drawBottomFade(c, s)
            hDots(c, cx, s * 0.92f, 2, 1, s)
        }

        private fun dGo(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.048f; c.drawText(tFmt.format(Date()), cx, s * 0.13f, pu)
            pt.color = Color.WHITE; pt.textSize = s * 0.058f; c.drawText(TrackerState.sport.title, cx, s * 0.22f, pt)
            val r = s * 0.155f; goR.set(cx - r, cy - r - s * 0.02f, cx + r, cy + r - s * 0.02f)
            pf.color = if (TrackerState.gpsLocked) 0xFF16A34A.toInt() else 0xFFD97706.toInt(); c.drawCircle(goR.centerX(), goR.centerY(), r, pf)
            pt.color = Color.WHITE; pt.textSize = s * 0.092f; c.drawText("GO", goR.centerX(), goR.centerY() + s * 0.032f, pt)
            val gx = cx - s * 0.29f; val gy = cy - s * 0.02f
            pt.color = if (TrackerState.gpsLocked) 0xFF22C55E.toInt() else 0xFFD97706.toInt(); pt.textSize = s * 0.044f; c.drawText("GPS", gx, gy - s * 0.005f, pt)
            pu.color = 0xFFCBD5E1.toInt(); pu.textSize = s * 0.042f; c.drawText(if (TrackerState.gpsLocked) "±${TrackerState.gpsAccuracyM.roundToInt()}м" else "поиск", gx, gy + s * 0.055f, pu)
            val hx = cx + s * 0.29f
            pt.color = 0xFF94A3B8.toInt(); pt.textSize = s * 0.044f; c.drawText("ЧСС", hx, gy - s * 0.005f, pt)
            pu.color = Color.WHITE; pu.textSize = s * 0.052f; c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", hx, gy + s * 0.055f, pu)
            val gr = s * 0.082f; gearR.set(cx - gr, s * 0.72f, cx + gr, s * 0.72f + gr * 2f)
            pf.color = 0xFF23272F.toInt(); c.drawCircle(gearR.centerX(), gearR.centerY(), gr, pf)
            ps.color = 0xFFE2E8F0.toInt(); ps.strokeWidth = s * 0.012f; c.drawCircle(gearR.centerX(), gearR.centerY(), gr * 0.36f, ps)
            vDots(c, cx, cy, s * 0.43f, 0, s)
        }

        private fun dCfg(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.046f; c.drawText("НАСТРОЙКИ", cx, s * 0.16f, pu)
            val rh = s * 0.145f
            listOf("Трек: " + (TrackerState.preloadedRoute?.name?.take(12) ?: "выкл"), "Автопауза: " + if (TrackerState.autoPauseEnabled) "вкл" else "выкл", "Единицы: " + if (TrackerState.useKmh) "км/ч" else "мин/км").forEachIndexed { i, txt ->
                val top = s * (0.24f + i * 0.19f); rows[i].set(cx - s * 0.36f, top, cx + s * 0.36f, top + rh)
                pf.color = 0xFF1F242D.toInt(); c.drawRoundRect(rows[i], rh / 2f, rh / 2f, pf)
                pt.color = 0xFFF8FAFC.toInt(); pt.textSize = s * 0.048f; c.drawText(txt, cx, rows[i].centerY() + s * 0.016f, pt)
            }
            vDots(c, cx, cy, s * 0.43f, 1, s)
        }

        private fun dDetTop(c: Canvas, cx: Float, cy: Float, s: Float) {
            val w = selW ?: return
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.044f; c.drawText("${dFmt.format(Date(w.startMs))} · ${w.sport.title}", cx, s * 0.15f, pu)
            val valid = selPts.filter { !it.lat.isNaN() && !it.lon.isNaN() && (it.lat != 0.0 || it.lon != 0.0) }
            if (valid.size >= 2) {
                var a0 = 999.0; var a1 = -999.0; var o0 = 999.0; var o1 = -999.0
                for (p in valid) { if (p.lat < a0) a0 = p.lat; if (p.lat > a1) a1 = p.lat; if (p.lon < o0) o0 = p.lon; if (p.lon > o1) o1 = p.lon }
                val ma = (a0 + a1) / 2.0; val mo = (o0 + o1) / 2.0; val ca = cos(Math.toRadians(ma)).coerceAtLeast(0.1)
                val sc = min((s * 0.56) / max((o1 - o0) * ca, 0.0002), (s * 0.36) / max(a1 - a0, 0.0002))
                // Разрываем линию на пустых пропусках сигнала (без прямых хорд)
                var started = false; pth.reset()
                for (p in selPts) {
                    if (p.lat.isNaN() || p.lon.isNaN() || (p.lat == 0.0 && p.lon == 0.0)) { started = false; continue }
                    val px = cx + ((p.lon - mo) * ca * sc).toFloat()
                    val py = s * 0.42f - ((p.lat - ma) * sc).toFloat()
                    if (!started) { pth.moveTo(px, py); started = true } else pth.lineTo(px, py)
                }
                if (started) { ps.color = 0xFFFF6B00.toInt(); ps.strokeWidth = s * 0.013f; c.drawPath(pth, ps) }
            } else { pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.048f; c.drawText("Нет GPS-трека", cx, s * 0.42f, pu) }
            pt.color = Color.WHITE; pt.textSize = s * 0.090f; c.drawText("${fKm(w.distM)} км", cx, s * 0.74f, pt)
            pu.color = 0xFFCBD5E1.toInt(); pu.textSize = s * 0.056f; c.drawText(fDur(w.activeMs), cx, s * 0.84f, pu)
            vDots(c, cx, cy, s * 0.43f, 0, s)
        }

        private fun dDetLow(c: Canvas, cx: Float, cy: Float, s: Float) {
            val w = selW ?: return
            pu.color = 0xFFCBD5E1.toInt(); pu.textSize = s * 0.045f
            c.drawText("${fPace(avgSpd(w.distM, w.activeMs), w.sport.defaultKmh)} · ЧСС ${w.avgHr} · +${w.ascentM.roundToInt()}м", cx, s * 0.165f, pu)

            val hasBat = w.startBat in 1..100 && w.endBat in 1..100
            if (hasBat) {
                val used = (w.startBat - w.endBat).coerceAtLeast(0)
                pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.039f
                c.drawText("Заряд: ${w.startBat}% → ${w.endBat}% (-${used}%)", cx, s * 0.225f, pu)
            }

            val barY = s * if (hasBat) 0.26f else 0.22f
            val tz = w.zoneSec.sum().coerceAtLeast(1); val bw = s * 0.62f; var bx = cx - bw / 2f
            for (z in 0..4) { val sw = bw * (w.zoneSec[z].toFloat() / tz); if (sw > 2f) { pf.color = HrZones.colorOf(z + 1); c.drawRect(bx, barY, bx + sw - 2f, barY + s * 0.035f, pf) }; bx += sw }

            val bh = s * 0.125f
            val b0Y = s * 0.34f
            rows[0].set(cx - s * 0.34f, b0Y, cx + s * 0.34f, b0Y + bh); pf.color = 0xFF1F242D.toInt(); c.drawRoundRect(rows[0], bh / 2f, bh / 2f, pf)
            pt.color = 0xFF7DD3FC.toInt(); pt.textSize = s * 0.048f; c.drawText("На карту как фон", cx, rows[0].centerY() + s * 0.016f, pt)

            val b1Y = s * 0.495f
            rows[1].set(cx - s * 0.34f, b1Y, cx - s * 0.02f, b1Y + bh); pf.color = 0xFF16A34A.toInt(); c.drawRoundRect(rows[1], bh / 2f, bh / 2f, pf)
            pt.color = Color.WHITE; pt.textSize = s * 0.050f; c.drawText(if (w.synced) ".fit ✓" else "В .fit", rows[1].centerX(), rows[1].centerY() + s * 0.016f, pt)
            rows[2].set(cx + s * 0.02f, b1Y, cx + s * 0.34f, b1Y + bh); pf.color = 0xFF2563EB.toInt(); c.drawRoundRect(rows[2], bh / 2f, bh / 2f, pf)
            c.drawText("В .gpx", rows[2].centerX(), rows[2].centerY() + s * 0.016f, pt)

            rows[3].set(cx - s * 0.24f, s * 0.675f, cx + s * 0.24f, s * 0.795f); pt.color = 0xFFEF4444.toInt(); pt.textSize = s * 0.048f
            c.drawText(if (System.currentTimeMillis() < delUntil) "Точно удалить?" else "Удалить", cx, rows[3].centerY() + s * 0.015f, pt)
            vDots(c, cx, cy, s * 0.43f, 1, s)
        }

        private fun dPause(c: Canvas, cx: Float, cy: Float, s: Float) {
            val p = TrackerState.isPaused || TrackerState.isAutoPaused
            if (p) { ps.color = 0xFFD97706.toInt(); ps.strokeWidth = s * 0.018f; c.drawCircle(cx, cy, s * 0.485f, ps) }
            pt.color = if (p) 0xFFF59E0B.toInt() else Color.WHITE; pt.textSize = s * 0.058f; c.drawText(if (p) "ПАУЗА" else TrackerState.sport.title, cx, s * 0.24f, pt)
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.048f; c.drawText("${fDur(TrackerState.activeMs)} · ${fKm(TrackerState.distM)} км", cx, s * 0.32f, pu)
            val bh = s * 0.22f; val d = s * 0.034f
            stopR.set(cx - s * 0.38f, cy - bh * 0.35f, cx - s * 0.04f, cy + bh * 0.65f)
            pf.color = if (holdingStop) 0xFF991B1B.toInt() else 0xFFC62828.toInt()
            c.drawRoundRect(stopR, bh / 2f, bh / 2f, pf)

            if (holdingStop) {
                val prog = ((SystemClock.uptimeMillis() - stopHoldStartMs).toFloat() / stopHoldDurMs).coerceIn(0f, 1f)
                val pad = s * 0.016f
                stopRingR.set(stopR.left - pad, stopR.top - pad, stopR.right + pad, stopR.bottom + pad)
                val rr = bh / 2f + pad
                stopRingPath.reset()
                stopRingPath.addRoundRect(stopRingR, rr, rr, Path.Direction.CW)
                ps.color = 0x44FFFFFF; ps.strokeWidth = s * 0.013f
                c.drawPath(stopRingPath, ps)
                stopMeasure.setPath(stopRingPath, false)
                stopProgPath.reset()
                stopMeasure.getSegment(0f, stopMeasure.length * prog, stopProgPath, true)
                ps.color = Color.WHITE; ps.strokeWidth = s * 0.015f
                c.drawPath(stopProgPath, ps)
                postInvalidateOnAnimation()
            }

            ps.color = Color.WHITE; ps.strokeWidth = s * 0.017f; val sx = stopR.centerX(); val sy = stopR.centerY()
            c.drawLine(sx - d, sy - d, sx + d, sy + d, ps); c.drawLine(sx + d, sy - d, sx - d, sy + d, ps)

            pauseR.set(cx + s * 0.04f, cy - bh * 0.35f, cx + s * 0.38f, cy + bh * 0.65f)
            pf.color = 0xFF16A34A.toInt(); c.drawRoundRect(pauseR, bh / 2f, bh / 2f, pf)
            val px = pauseR.centerX(); val py = pauseR.centerY(); pf.color = Color.WHITE
            if (p) { pth.reset(); pth.moveTo(px - d * 0.7f, py - d); pth.lineTo(px + d * 1.1f, py); pth.lineTo(px - d * 0.7f, py + d); pth.close(); c.drawPath(pth, pf) }
            else { c.drawRect(px - d * 0.85f, py - d, px - d * 0.25f, py + d, pf); c.drawRect(px + d * 0.25f, py - d, px + d * 0.85f, py + d, pf) }

            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.039f
            c.drawText("Удерж. Стоп", sx, stopR.bottom + s * 0.068f, pu)
            c.drawText(if (p) "Продолжить" else "Пауза", px, pauseR.bottom + s * 0.068f, pu)
            hDots(c, cx, s * 0.92f, 3, 0, s)
        }

        private fun dMain(c: Canvas, cx: Float, cy: Float, s: Float) {
            val p = TrackerState.isPaused || TrackerState.isAutoPaused; val z = HrZones.zoneOf(TrackerState.curHr)
            val mc = if (amb) 0xFF9CA3AF.toInt() else 0xFFF8FAFC.toInt(); val sc = if (amb) 0xFF4B5563.toInt() else 0xFF64748B.toInt()
            val ar = s * 0.45f; arc.set(cx - ar, cy - ar, cx + ar, cy + ar)
            val st = floatArrayOf(140f, 193.5f, 247f, 300.5f, 354f)
            for (i in 1..5) {
                val act = i == z; if (amb && !act) continue
                ps.color = if (amb) HrZones.dimColorOf(i) else HrZones.colorOf(i)
                ps.alpha = if (act || amb) 255 else 75
                ps.strokeWidth = if (act) s * (if (amb) 0.015f else 0.026f) else s * 0.013f
                c.drawArc(arc, st[i - 1], 46f, false, ps)
            }
            ps.alpha = 255
            if (p && !amb) { ps.color = 0xFFD97706.toInt(); ps.strokeWidth = s * 0.014f; c.drawCircle(cx, cy, s * 0.488f, ps) }

            // Дистанция (+9%)
            pt.color = mc; pt.textSize = s * 0.158f; c.drawText(fKm(TrackerState.distM), cx - s * 0.04f, s * 0.305f, pt)
            pu.color = sc; pu.textSize = s * 0.052f; c.drawText("км", cx + s * 0.21f, s * 0.305f, pu)

            if (!amb) { ps.color = 0xFF1E242E.toInt(); ps.strokeWidth = 2f; c.drawLine(cx - s * 0.28f, s * 0.365f, cx + s * 0.28f, s * 0.365f, ps) }

            // Время и пульс (+5%)
            pt.color = mc; pt.textSize = s * 0.094f; c.drawText(fDur(TrackerState.activeMs), cx - s * 0.19f, s * 0.505f, pt)
            pu.color = sc; pu.textSize = s * 0.037f; c.drawText(if (p) "ПАУЗА" else "ВРЕМЯ", cx - s * 0.19f, s * 0.565f, pu)

            val hc = if (amb) mc else (if (z > 0) HrZones.colorOf(z) else mc)
            pt.color = hc; pt.textSize = s * 0.106f; c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", cx + s * 0.19f, s * 0.505f, pt)
            pu.color = sc; pu.textSize = s * 0.037f; c.drawText("ПУЛЬС", cx + s * 0.19f, s * 0.565f, pu)

            // Темп / Скорость (+10%, переключение одним тапом)
            pt.color = if (amb) mc else 0xFFFF8C1A.toInt(); pt.textSize = s * 0.148f; c.drawText(fPace(TrackerState.curSpeedMs, TrackerState.useKmh), cx - s * 0.04f, s * 0.745f, pt)
            pu.color = sc; pu.textSize = s * 0.048f; c.drawText(if (TrackerState.useKmh) "км/ч" else "/км", cx + s * 0.20f, s * 0.745f, pu)

            pu.textSize = s * 0.043f; c.drawText("ср. ${fPace(avgSpd(TrackerState.distM, TrackerState.activeMs), TrackerState.useKmh)}", cx, s * 0.815f, pu)
            pu.textSize = s * 0.042f; c.drawText("${tFmt.format(Date())} · ${batPct()}%", cx, s * 0.880f, pu)

            hDots(c, cx, s * 0.938f, 3, 1, s); vDots(c, cx, cy, s * 0.39f, 0, s)
        }

        private fun dExt(c: Canvas, cx: Float, cy: Float, s: Float) {
            pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.040f; c.drawText(if (TrackerState.useKmh) "СРЕДНЯЯ СКОРОСТЬ" else "СРЕДНИЙ ТЕМП", cx, s * 0.18f, pu)
            pt.color = Color.WHITE; pt.textSize = s * 0.105f; c.drawText(fPace(avgSpd(TrackerState.distM, TrackerState.activeMs), TrackerState.useKmh), cx, s * 0.30f, pt)
            ps.color = 0xFF1F242D.toInt(); ps.strokeWidth = 2f
            c.drawLine(cx - s * 0.32f, s * 0.35f, cx + s * 0.32f, s * 0.35f, ps); c.drawLine(cx, s * 0.35f, cx, s * 0.75f, ps); c.drawLine(cx - s * 0.32f, s * 0.56f, cx + s * 0.32f, s * 0.56f, ps)
            pt.color = 0xFF22C55E.toInt(); pt.textSize = s * 0.075f; c.drawText("+${TrackerState.ascentM.roundToInt()}м", cx - s * 0.17f, s * 0.47f, pt)
            pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.036f; c.drawText("ПОДЪЁМ", cx - s * 0.17f, s * 0.53f, pu)
            pt.color = 0xFF38BDF8.toInt(); c.drawText("-${TrackerState.descentM.roundToInt()}м", cx + s * 0.17f, s * 0.47f, pt); c.drawText("СПУСК", cx + s * 0.17f, s * 0.53f, pu)
            pt.color = 0xFFE5E7EB.toInt(); c.drawText(if (TrackerState.curAltM.isNaN()) "--" else "${TrackerState.curAltM.roundToInt()}м", cx - s * 0.17f, s * 0.67f, pt); c.drawText("ВЫСОТА", cx - s * 0.17f, s * 0.73f, pu)
            c.drawText(if (TrackerState.curCad > 0) "${TrackerState.curCad}" else "--", cx + s * 0.17f, s * 0.67f, pt); c.drawText("КАДЕНС", cx + s * 0.17f, s * 0.73f, pu)
            pu.color = 0xFF94A3B8.toInt(); pu.textSize = s * 0.044f; c.drawText("GPS ±${if (TrackerState.gpsLocked) TrackerState.gpsAccuracyM.roundToInt() else 99}м", cx, s * 0.85f, pu)
            vDots(c, cx, cy, s * 0.43f, 1, s)
        }

        private fun dMap(c: Canvas, cx: Float, cy: Float, s: Float) {
            val rt = TrackerState.preloadedRoute; val pts = synchronized(TrackerState.points) { TrackerState.points.toList() }
            val hasP = !TrackerState.curLat.isNaN() && !TrackerState.curLon.isNaN()
            val rLa = when { hasP -> TrackerState.curLat; rt != null && rt.points.isNotEmpty() -> rt.points[0].lat; else -> Double.NaN }
            val rLo = when { hasP -> TrackerState.curLon; rt != null && rt.points.isNotEmpty() -> rt.points[0].lon; else -> Double.NaN }
            val scM = zooms[zIdx]; val mpp = (scM * 2.0) / (s * 0.82)
            if (!rLa.isNaN()) {
                val mLa = 111320.0; val mLo = 111320.0 * cos(Math.toRadians(rLa)).coerceAtLeast(0.1)
                if (rt != null && rt.points.size >= 2) {
                    pth.reset(); rt.points.forEachIndexed { i, p -> val x = cx + ((p.lon - rLo) * mLo / mpp).toFloat(); val y = cy - ((p.lat - rLa) * mLa / mpp).toFloat(); if (i == 0) pth.moveTo(x, y) else pth.lineTo(x, y) }
                    ps.color = if (amb) 0xFF525860.toInt() else 0xFF38BDF8.toInt(); ps.strokeWidth = s * 0.007f; c.drawPath(pth, ps)
                }
                var st = false; pth.reset()
                for (p in pts) {
                    if (p.lat.isNaN() || p.lon.isNaN() || (p.lat == 0.0 && p.lon == 0.0)) { st = false; continue }
                    val x = cx + ((p.lon - rLo) * mLo / mpp).toFloat(); val y = cy - ((p.lat - rLa) * mLa / mpp).toFloat()
                    if (!st) { pth.moveTo(x, y); st = true } else pth.lineTo(x, y)
                }
                if (st) { ps.color = if (amb) 0xFFD1D5DB.toInt() else 0xFFFF6B00.toInt(); ps.strokeWidth = s * 0.015f; c.drawPath(pth, ps) }
                if (hasP) {
                    c.save(); c.rotate(TrackerState.curBearing, cx, cy); val a = s * 0.028f
                    pth.reset(); pth.moveTo(cx, cy - a * 1.2f); pth.lineTo(cx + a * 0.9f, cy + a); pth.lineTo(cx, cy + a * 0.45f); pth.lineTo(cx - a * 0.9f, cy + a); pth.close()
                    pf.color = if (amb) 0xFFD1D5DB.toInt() else Color.WHITE; c.drawPath(pth, pf); c.restore()
                }
            } else { pu.color = 0xFF64748B.toInt(); pu.textSize = s * 0.048f; c.drawText("Поиск GPS...", cx, cy, pu) }

            val barLen = (scM * 0.5 / mpp).toFloat().coerceIn(s * 0.14f, s * 0.24f)
            val rx = s * 0.932f
            val yTop = cy - barLen / 2f; val yBot = cy + barLen / 2f
            ps.color = if (amb) 0xFF4B5563.toInt() else 0xFF64748B.toInt(); ps.strokeWidth = 2f
            c.drawLine(rx, yTop, rx, yBot, ps)
            c.drawLine(rx - 6f, yTop, rx, yTop, ps)
            c.drawLine(rx - 6f, yBot, rx, yBot, ps)
            val tx = rx - s * 0.042f
            c.save()
            c.rotate(90f, tx, cy)
            pu.color = ps.color; pu.textSize = s * 0.032f
            val scLabel = if (scM >= 1000f) "${(scM / 1000f).roundToInt()} км" else "${scM.roundToInt()} м"
            c.drawText(scLabel, tx, cy + s * 0.011f, pu)
            c.restore()

            pf.shader = LinearGradient(0f, 0f, 0f, s * 0.28f, 0xF0000000.toInt(), 0x00000000, Shader.TileMode.CLAMP); c.drawRect(0f, 0f, width.toFloat(), s * 0.28f, pf)
            pf.shader = LinearGradient(0f, s * 0.72f, 0f, s, 0x00000000, 0xF0000000.toInt(), Shader.TileMode.CLAMP); c.drawRect(0f, s * 0.72f, width.toFloat(), height.toFloat(), pf); pf.shader = null
            val z = HrZones.zoneOf(TrackerState.curHr)
            if (z > 0) { val ra = s * 0.47f; arc.set(cx - ra, cy - ra, cx + ra, cy + ra); ps.color = if (amb) HrZones.dimColorOf(z) else HrZones.colorOf(z); ps.strokeWidth = s * 0.014f; c.drawArc(arc, 250f, 40f, false, ps) }
            val mc = if (amb) 0xFF9CA3AF.toInt() else 0xFFF8FAFC.toInt(); val sc = if (amb) 0xFF6B7280.toInt() else 0xFF94A3B8.toInt()
            pu.color = sc; pu.textSize = s * 0.044f; c.drawText(fDur(TrackerState.activeMs), cx, s * 0.145f, pu)
            pt.color = mc; pt.textSize = s * 0.080f; c.drawText(fPace(TrackerState.curSpeedMs, TrackerState.useKmh) + if (TrackerState.useKmh) " км/ч" else " /км", cx, s * 0.235f, pt)
            pt.textSize = s * 0.058f
            val dt = if (rt != null && rt.totalDistM > 100.0) String.format(Locale.US, "%.1f/%.1f", TrackerState.distM / 1000.0, rt.totalDistM / 1000.0) else "${fKm(TrackerState.distM)} км"
            c.drawText(dt, cx - s * 0.12f, s * 0.83f, pt)
            val hc = if (amb) mc else (if (z > 0) HrZones.colorOf(z) else mc)
            pt.color = hc; pt.textSize = s * 0.062f; c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", cx + s * 0.16f, s * 0.83f, pt)
            hDots(c, cx, s * 0.93f, 3, 2, s)
        }
    }
}
""")
