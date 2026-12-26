import os
import shutil
import zlib
import struct
import math
import subprocess

APP_ID = "com.skitracker.wear"

def write_file(path, content):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def make_icon(filename, size=192):
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    raw = bytearray()
    c = size / 2.0
    r_out = size * 0.46
    r_ring = size * 0.39
    for y in range(size):
        raw.append(0)
        for x in range(size):
            d = math.hypot(x - c, y - c)
            if d > r_out:
                raw.extend((0, 0, 0, 0))
            elif d >= r_ring:
                # Оранжевая дуга сверху, тёмно-серое кольцо снизу
                ang = math.degrees(math.atan2(y - c, x - c))
                if -150 <= ang <= -30:
                    raw.extend((255, 107, 0, 255))
                else:
                    raw.extend((48, 54, 64, 255))
            else:
                # Внутри: диагональный зигзаг трека
                nx = (x - c) / r_ring
                ny = (y - c) / r_ring
                # Линия трека y = -0.35 * sin(nx * 3.1)
                ty = -0.32 * math.sin(nx * 3.2)
                if -0.65 <= nx <= 0.65 and abs(ny - ty) < 0.11:
                    raw.extend((255, 107, 0, 255))
                elif math.hypot(nx - 0.65, ny + 0.32 * math.sin(0.65 * 3.2)) < 0.14:
                    raw.extend((255, 255, 255, 255))
                else:
                    raw.extend((14, 16, 20, 255))

    def chunk(t, d):
        return struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(filename, "wb") as f:
        f.write(png)

# Проверяем, сохранён ли уже release.keystore в Git (чтобы экспортировать его только в первый раз)
has_git_ks = subprocess.run(
    ["git", "ls-files", "--error-unmatch", "release.keystore"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
).returncode == 0
if not has_git_ks:
    open(".need_keystore_export", "w").close()
elif os.path.exists(".need_keystore_export"):
    os.remove(".need_keystore_export")

# Чистим старые исходники
for d in ("app/src/main/java", "app/src/main/res", "mobile/src/main/java", "mobile/src/main/res"):
    if os.path.exists(d):
        shutil.rmtree(d)

# 1. Корневые файлы Gradle
write_file("build.gradle.kts", r"""plugins {
    id("com.android.application") version "8.4.1" apply false
    id("org.jetbrains.kotlin.android") version "1.9.23" apply false
}
""")

write_file("settings.gradle.kts", r"""pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "SkiTracker"
include(":app", ":mobile")
""")

write_file("gradle.properties", r"""org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
""")

# 2. app/build.gradle.kts (модуль для часов + копирование mobile APK и ключа для старого build.yml)
write_file("app/build.gradle.kts", f"""plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}

android {{
    namespace = "{APP_ID}"
    compileSdk = 34

    defaultConfig {{
        applicationId = "{APP_ID}"
        minSdk = 30
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }}

    signingConfigs {{
        create("release") {{
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true
            enableV2Signing = true
            enableV3Signing = false
        }}
    }}

    buildTypes {{
        release {{
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }}
    }}

    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}

    kotlinOptions {{
        jvmTarget = "17"
    }}
}}

dependencies {{
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.wear:wear:1.3.0")
    implementation("androidx.wear:wear-ongoing:1.0.0")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("com.google.android.gms:play-services-wearable:18.2.0")
}}

tasks.configureEach {{
    if (name == "assembleRelease") {{
        dependsOn(":mobile:assembleRelease")
        doLast {{
            val outDir = layout.buildDirectory.dir("outputs/apk/release").get().asFile
            outDir.mkdirs()
            val mobApk = rootProject.file("mobile/build/outputs/apk/release/mobile-release.apk")
            if (mobApk.exists()) {{
                mobApk.copyTo(File(outDir, "mobile-release.apk"), overwrite = true)
            }}
            val ks = rootProject.file("release.keystore")
            if (ks.exists() && rootProject.file(".need_keystore_export").exists()) {{
                ks.copyTo(File(outDir, "RENAME_TO_release.keystore.apk"), overwrite = true)
            }}
        }}
    }}
}}
""")

# 3. mobile/build.gradle.kts (невидимый помощник на телефон — тот же applicationId и ключ!)
write_file("mobile/build.gradle.kts", f"""plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}

android {{
    namespace = "{APP_ID}"
    compileSdk = 34

    defaultConfig {{
        applicationId = "{APP_ID}"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }}

    signingConfigs {{
        create("release") {{
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true
            enableV2Signing = true
            enableV3Signing = false
        }}
    }}

    buildTypes {{
        release {{
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }}
    }}

    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}

    kotlinOptions {{
        jvmTarget = "17"
    }}
}}

dependencies {{
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("com.google.android.gms:play-services-wearable:18.2.0")
}}
""")

# Иконки и строки
make_icon("app/src/main/res/drawable-nodpi/ic_launcher.png")
make_icon("mobile/src/main/res/drawable-nodpi/ic_launcher.png")

write_file("app/src/main/res/values/strings.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Трекер</string>
</resources>
""")

write_file("mobile/src/main/res/values/strings.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Трекер Мост</string>
</resources>
""")

# 4. Манифест и исходники :mobile (помощник на телефон)
write_file("mobile/src/main/AndroidManifest.xml", r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="*/*" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="content" android:mimeType="*/*" />
                <data android:scheme="file" android:mimeType="*/*" />
            </intent-filter>
        </activity>

        <service
            android:name=".PhoneWearService"
            android:exported="true">
            <intent-filter>
                <action android:name="com.google.android.gms.wearable.CHANNEL_EVENT" />
                <data android:scheme="wear" android:host="*" android:pathPrefix="/skitracker" />
            </intent-filter>
        </service>
    </application>
</manifest>
""")

write_file("mobile/src/main/java/com/skitracker/wear/PhoneWearService.kt", r"""package com.skitracker.wear

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import androidx.core.app.NotificationCompat
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.ChannelClient
import com.google.android.gms.wearable.Wearable
import com.google.android.gms.wearable.WearableListenerService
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
                val input = Tasks.await(client.getInputStream(channel))
                val bytes = input.use { it.readBytes() }
                try { Tasks.await(client.close(channel)) } catch (_: Exception) {}
                if (bytes.isNotEmpty()) {
                    saveToDownloads(fileName, bytes, isFit)
                    notifySaved(fileName, isFit)
                }
            } catch (_: Exception) {
                try { client.close(channel) } catch (_: Exception) {}
            }
        }.start()
    }

    private fun saveToDownloads(fileName: String, bytes: ByteArray, isFit: Boolean) {
        val mime = if (isFit) "application/octet-stream" else "application/gpx+xml"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val values = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                put(MediaStore.MediaColumns.MIME_TYPE, mime)
                put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/SkiTracker")
            }
            val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
            if (uri != null) {
                contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
            }
        } else {
            val dir = File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "SkiTracker")
            dir.mkdirs()
            File(dir, fileName).writeBytes(bytes)
        }
    }

    private fun notifySaved(fileName: String, isFit: Boolean) {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val chId = "skitracker_sync"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            nm.createNotificationChannel(
                NotificationChannel(chId, "Синхронизация часов", NotificationManager.IMPORTANCE_DEFAULT)
            )
        }
        val url = if (isFit) "https://fit.suunto.com" else "https://www.sports-tracker.com"
        val openIntent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
        val pi = PendingIntent.getActivity(
            this, fileName.hashCode(), openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val notif = NotificationCompat.Builder(this, chId)
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentTitle("Файл сохранен в Downloads/SkiTracker")
            .setContentText("$fileName — нажмите, чтобы открыть Suunto")
            .setContentIntent(pi)
            .setAutoCancel(true)
            .build()
        try {
            nm.notify(fileName.hashCode(), notif)
        } catch (_: SecurityException) {}
    }
}
""")

write_file("mobile/src/main/java/com/skitracker/wear/MainActivity.kt", r"""package com.skitracker.wear

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.OpenableColumns
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.Wearable

class MainActivity : ComponentActivity() {

    private lateinit var statusView: TextView

    private val pickGpx = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) sendGpxUriToWatch(uri, false)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Если открыли через "Поделиться" / "Открыть с помощью" GPX-файл
        val sharedUri = extractIncomingUri(intent)
        if (sharedUri != null) {
            sendGpxUriToWatch(sharedUri, true)
            return
        }

        val dp = resources.displayMetrics.density
        val pad = (24 * dp).toInt()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setBackgroundColor(0xFF111316.toInt())
            setPadding(pad, (48 * dp).toInt(), pad, pad)
        }

        val title = TextView(this).apply {
            text = "Трекер Мост (Suunto)"
            textSize = 22f
            setTextColor(Color.WHITE)
            setPadding(0, 0, 0, (12 * dp).toInt())
        }
        statusView = TextView(this).apply {
            text = "Проверка связи с часами..."
            textSize = 14f
            setTextColor(0xFF94A3B8.toInt())
            setPadding(0, 0, 0, (28 * dp).toInt())
        }

        fun makeBtn(label: String, bg: Int, onClick: () -> Unit): Button {
            return Button(this).apply {
                text = label
                setTextColor(Color.WHITE)
                setBackgroundColor(bg)
                val lp = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    (52 * dp).toInt()
                )
                lp.bottomMargin = (14 * dp).toInt()
                layoutParams = lp
                setOnClickListener { onClick() }
            }
        }

        root.addView(title)
        root.addView(statusView)
        root.addView(makeBtn("Отправить .gpx трек на часы", 0xFF2563EB.toInt()) {
            pickGpx.launch(arrayOf("*/*"))
        })
        root.addView(makeBtn("Открыть fit.suunto.com", 0xFF16A34A.toInt()) {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://fit.suunto.com")))
        })
        root.addView(makeBtn("Обновить статус часов", 0xFF23272F.toInt()) {
            refreshWatchStatus()
        })

        setContentView(root)

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        refreshWatchStatus()
    }

    @Suppress("DEPRECATION")
    private fun extractIncomingUri(i: Intent?): Uri? {
        if (i == null) return null
        return when (i.action) {
            Intent.ACTION_SEND -> i.getParcelableExtra(Intent.EXTRA_STREAM)
            Intent.ACTION_VIEW -> i.data
            else -> null
        }
    }

    private fun refreshWatchStatus() {
        Thread {
            try {
                val nodes = Tasks.await(Wearable.getNodeClient(this).connectedNodes)
                val msg = if (nodes.isEmpty()) "Часы не подключены по Bluetooth"
                else "Подключены: " + nodes.joinToString { it.displayName }
                runOnUiThread { statusView.text = msg }
            } catch (e: Exception) {
                runOnUiThread { statusView.text = "Нет Wear OS сервиса: ${e.message}" }
            }
        }.start()
    }

    private fun queryFileName(uri: Uri): String {
        var name = "route.gpx"
        contentResolver.query(uri, null, null, null, null)?.use { c ->
            val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (idx >= 0 && c.moveToFirst()) name = c.getString(idx) ?: name
        }
        return name.replace(Regex("[^a-zA-Z0-9._-]"), "_")
    }

    private fun sendGpxUriToWatch(uri: Uri, finishAfter: Boolean) {
        val fileName = queryFileName(uri)
        Thread {
            try {
                val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() }
                    ?: throw IllegalStateException("Пустой файл")
                val nodes = Tasks.await(Wearable.getNodeClient(this).connectedNodes)
                if (nodes.isEmpty()) throw IllegalStateException("Часы не найдены")
                val cc = Wearable.getChannelClient(this)
                for (node in nodes) {
                    val ch = Tasks.await(cc.openChannel(node.id, "/skitracker/gpx/$fileName"))
                    Tasks.await(cc.getOutputStream(ch)).use { out ->
                        out.write(bytes)
                        out.flush()
                    }
                    try { Tasks.await(cc.close(ch)) } catch (_: Exception) {}
                }
                runOnUiThread {
                    Toast.makeText(this, "Трек отправлен на часы: $fileName", Toast.LENGTH_LONG).show()
                    if (finishAfter) finish()
                }
            } catch (e: Exception) {
                runOnUiThread {
                    Toast.makeText(this, "Ошибка отправки: ${e.message}", Toast.LENGTH_LONG).show()
                    if (finishAfter) finish()
                }
            }
        }.start()
    }
}
""")
# 5. Манифест часов (:app)
write_file("app/src/main/AndroidManifest.xml", r"""<?xml version="1.0" encoding="utf-8"?>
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

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name">

        <uses-library
            android:name="com.google.android.wearable"
            android:required="false" />

        <meta-data
            android:name="com.google.android.wearable.standalone"
            android:value="true" />

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleInstance"
            android:label="@string/app_name"
            android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".TrackerService"
            android:exported="false"
            android:foregroundServiceType="location|health" />

        <service
            android:name=".WatchGpxListenerService"
            android:exported="true">
            <intent-filter>
                <action android:name="com.google.android.gms.wearable.CHANNEL_EVENT" />
                <data android:scheme="wear" android:host="*" android:pathPrefix="/skitracker/gpx" />
            </intent-filter>
        </service>
    </application>
</manifest>
""")

# 6. Модели, локальная история, черновик и парсер GPX
write_file("app/src/main/java/com/skitracker/wear/ModelsAndStorage.kt", r"""package com.skitracker.wear

import android.content.Context
import java.io.File
import java.util.Locale
import kotlin.math.*

enum class SportType(
    val title: String,
    val fitCode: Int,
    val defaultKmh: Boolean
) {
    SKI_XC("Лыжные гонки", 12, false),
    KAYAK("Байдарка", 41, true),
    RUN("Бег на улице", 1, false),
    HIKE("Поход", 17, false);

    companion object {
        fun fromName(s: String): SportType = values().firstOrNull { it.name == s } ?: SKI_XC
    }
}

data class LatLon(val lat: Double, val lon: Double)

data class TrackPoint(
    val tMs: Long,
    val lat: Double,
    val lon: Double,
    val altM: Double,
    val hr: Int,
    val cad: Int,
    val speedMs: Float,
    val distM: Double
)

data class WorkoutSummary(
    val id: String,
    val startMs: Long,
    val elapsedMs: Long,
    val activeMs: Long,
    val distM: Double,
    val avgHr: Int,
    val maxHr: Int,
    val ascentM: Double,
    val descentM: Double,
    val sport: SportType,
    val synced: Boolean,
    val zoneSec: IntArray
)

data class PreloadedRoute(
    val id: String,
    val name: String,
    val points: List<LatLon>,
    val totalDistM: Double
)

object HrZones {
    // 5 зон по ЧСС (можно легко подправить maxHr)
    fun zoneOf(hr: Int, maxHr: Int = 190): Int {
        if (hr <= 0) return 0
        val pct = hr * 100 / maxHr
        return when {
            pct < 60 -> 1
            pct < 70 -> 2
            pct < 80 -> 3
            pct < 90 -> 4
            else -> 5
        }
    }

    fun colorOf(zone: Int): Int = when (zone) {
        1 -> 0xFF38BDF8.toInt()
        2 -> 0xFF2DD4BF.toInt()
        3 -> 0xFF22C55E.toInt()
        4 -> 0xFFF59E0B.toInt()
        5 -> 0xFFEF4444.toInt()
        else -> 0xFF64748B.toInt()
    }
}

object GeoMath {
    fun distMeters(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
        val r = 6371000.0
        val dLat = Math.toRadians(lat2 - lat1)
        val dLon = Math.toRadians(lon2 - lon1)
        val a = sin(dLat / 2).pow(2) +
            cos(Math.toRadians(lat1)) * cos(Math.toRadians(lat2)) * sin(dLon / 2).pow(2)
        return 2 * r * atan2(sqrt(a), sqrt(1 - a))
    }

    fun routeLength(pts: List<LatLon>): Double {
        var sum = 0.0
        for (i in 1 until pts.size) {
            sum += distMeters(pts[i - 1].lat, pts[i - 1].lon, pts[i].lat, pts[i].lon)
        }
        return sum
    }
}

object WorkoutStore {
    private fun workoutsDir(ctx: Context): File = File(ctx.filesDir, "workouts").apply { mkdirs() }
    fun routesDir(ctx: Context): File = File(ctx.filesDir, "routes").apply { mkdirs() }
    private fun draftCsv(ctx: Context): File = File(ctx.filesDir, "draft.csv")
    private fun draftMeta(ctx: Context): File = File(ctx.filesDir, "draft.meta")

    fun startDraft(ctx: Context, sport: SportType, startMs: Long) {
        draftCsv(ctx).writeText("")
        draftMeta(ctx).writeText("${sport.name}|$startMs|0|0|0|0\n")
    }

    fun appendDraftPoint(ctx: Context, p: TrackPoint, activeMs: Long, ascent: Double, descent: Double, zoneSec: IntArray) {
        val line = String.format(
            Locale.US, "%d,%.7f,%.7f,%.1f,%d,%d,%.2f,%.2f\n",
            p.tMs, p.lat, p.lon, p.altM, p.hr, p.cad, p.speedMs, p.distM
        )
        draftCsv(ctx).appendText(line)
        val zStr = zoneSec.joinToString(",")
        val prev = draftMeta(ctx).takeIf { it.exists() }?.readText()?.trim()?.split("|")
        val sportName = prev?.getOrNull(0) ?: SportType.SKI_XC.name
        val startMs = prev?.getOrNull(1) ?: p.tMs.toString()
        draftMeta(ctx).writeText(
            String.format(Locale.US, "%s|%s|%d|%.1f|%.1f|%s\n", sportName, startMs, activeMs, ascent, descent, zStr)
        )
    }

    fun hasDraft(ctx: Context): Boolean {
        val f = draftCsv(ctx)
        return f.exists() && f.length() > 40
    }

    fun clearDraft(ctx: Context) {
        draftCsv(ctx).delete()
        draftMeta(ctx).delete()
    }

    fun recoverDraftAsWorkout(ctx: Context): WorkoutSummary? {
        if (!hasDraft(ctx)) return null
        val meta = draftMeta(ctx).takeIf { it.exists() }?.readText()?.trim()?.split("|") ?: return null
        val sport = SportType.fromName(meta.getOrElse(0) { "SKI_XC" })
        val startMs = meta.getOrNull(1)?.toLongOrNull() ?: System.currentTimeMillis()
        val activeMs = meta.getOrNull(2)?.toLongOrNull() ?: 0L
        val ascent = meta.getOrNull(3)?.toDoubleOrNull() ?: 0.0
        val descent = meta.getOrNull(4)?.toDoubleOrNull() ?: 0.0
        val zones = IntArray(5)
        meta.getOrNull(5)?.split(",")?.forEachIndexed { i, s ->
            if (i < 5) zones[i] = s.toIntOrNull() ?: 0
        }
        val pts = loadPointsFromFile(draftCsv(ctx))
        if (pts.isEmpty()) {
            clearDraft(ctx)
            return null
        }
        val endMs = pts.last().tMs
        val elapsed = (endMs - startMs).coerceAtLeast(activeMs)
        val hrs = pts.map { it.hr }.filter { it > 0 }
        val summary = WorkoutSummary(
            id = "w_$startMs",
            startMs = startMs,
            elapsedMs = elapsed,
            activeMs = activeMs.coerceAtLeast(1000L),
            distM = pts.last().distM,
            avgHr = if (hrs.isNotEmpty()) hrs.average().roundToInt() else 0,
            maxHr = hrs.maxOrNull() ?: 0,
            ascentM = ascent,
            descentM = descent,
            sport = sport,
            synced = false,
            zoneSec = zones
        )
        saveWorkout(ctx, summary, pts)
        clearDraft(ctx)
        return summary
    }

    fun saveWorkout(ctx: Context, s: WorkoutSummary, pts: List<TrackPoint>) {
        val dir = workoutsDir(ctx)
        val csv = File(dir, "${s.id}.csv")
        val sb = StringBuilder(pts.size * 56)
        for (p in pts) {
            sb.append(String.format(
                Locale.US, "%d,%.7f,%.7f,%.1f,%d,%d,%.2f,%.2f\n",
                p.tMs, p.lat, p.lon, p.altM, p.hr, p.cad, p.speedMs, p.distM
            ))
        }
        csv.writeText(sb.toString())
        writeMeta(ctx, s)
    }

    fun writeMeta(ctx: Context, s: WorkoutSummary) {
        val f = File(workoutsDir(ctx), "${s.id}.meta")
        val z = s.zoneSec.joinToString(",")
        f.writeText(
            String.format(
                Locale.US, "%s|%d|%d|%d|%.2f|%d|%d|%.1f|%.1f|%s|%d|%s\n",
                s.id, s.startMs, s.elapsedMs, s.activeMs, s.distM,
                s.avgHr, s.maxHr, s.ascentM, s.descentM, s.sport.name,
                if (s.synced) 1 else 0, z
            )
        )
    }

    fun markSynced(ctx: Context, id: String) {
        val list = listWorkouts(ctx)
        val item = list.firstOrNull { it.id == id } ?: return
        writeMeta(ctx, item.copy(synced = true))
    }

    fun deleteWorkout(ctx: Context, id: String) {
        val dir = workoutsDir(ctx)
        File(dir, "$id.meta").delete()
        File(dir, "$id.csv").delete()
    }

    fun listWorkouts(ctx: Context): List<WorkoutSummary> {
        val dir = workoutsDir(ctx)
        val metas = dir.listFiles { f -> f.name.endsWith(".meta") } ?: return emptyList()
        return metas.mapNotNull { parseMeta(it) }.sortedByDescending { it.startMs }
    }

    private fun parseMeta(f: File): WorkoutSummary? {
        return try {
            val parts = f.readText().trim().split("|")
            val zones = IntArray(5)
            parts.getOrNull(11)?.split(",")?.forEachIndexed { i, v ->
                if (i < 5) zones[i] = v.toIntOrNull() ?: 0
            }
            WorkoutSummary(
                id = parts[0],
                startMs = parts[1].toLong(),
                elapsedMs = parts[2].toLong(),
                activeMs = parts[3].toLong(),
                distM = parts[4].toDouble(),
                avgHr = parts[5].toInt(),
                maxHr = parts[6].toInt(),
                ascentM = parts[7].toDouble(),
                descentM = parts[8].toDouble(),
                sport = SportType.fromName(parts[9]),
                synced = parts[10] == "1",
                zoneSec = zones
            )
        } catch (_: Exception) { null }
    }

    fun loadWorkoutPoints(ctx: Context, id: String): List<TrackPoint> {
        return loadPointsFromFile(File(workoutsDir(ctx), "$id.csv"))
    }

    private fun loadPointsFromFile(f: File): List<TrackPoint> {
        if (!f.exists()) return emptyList()
        val out = ArrayList<TrackPoint>()
        f.forEachLine { line ->
            val p = line.split(",")
            if (p.size >= 8) {
                try {
                    out.add(TrackPoint(
                        tMs = p[0].toLong(),
                        lat = p[1].toDouble(),
                        lon = p[2].toDouble(),
                        altM = p[3].toDouble(),
                        hr = p[4].toInt(),
                        cad = p[5].toInt(),
                        speedMs = p[6].toFloat(),
                        distM = p[7].toDouble()
                    ))
                } catch (_: Exception) {}
            }
        }
        return out
    }

    fun listRoutes(ctx: Context): List<PreloadedRoute> {
        val out = ArrayList<PreloadedRoute>()
        val files = routesDir(ctx).listFiles { f -> f.name.endsWith(".gpx", true) } ?: emptyArray()
        for (f in files.sortedByDescending { it.lastModified() }) {
            val pts = parseGpxPoints(f.readText())
            if (pts.size >= 2) {
                out.add(PreloadedRoute(f.name, f.nameWithoutExtension, pts, GeoMath.routeLength(pts)))
            }
        }
        return out
    }

    fun routeFromWorkout(ctx: Context, s: WorkoutSummary): PreloadedRoute? {
        val pts = loadWorkoutPoints(ctx, s.id)
            .filter { !it.lat.isNaN() && !it.lon.isNaN() && (it.lat != 0.0 || it.lon != 0.0) }
            .map { LatLon(it.lat, it.lon) }
        if (pts.size < 2) return null
        return PreloadedRoute(s.id, "${s.sport.title} (${String.format(Locale.US, "%.1f", s.distM / 1000.0)} км)", pts, GeoMath.routeLength(pts))
    }

    fun parseGpxPoints(xml: String): List<LatLon> {
        val pts = ArrayList<LatLon>()
        val rx = Regex("""lat\s*=\s*["']([-0-9.]+)["'][^>]*lon\s*=\s*["']([-0-9.]+)["']""")
        for (m in rx.findAll(xml)) {
            val lat = m.groupValues[1].toDoubleOrNull()
            val lon = m.groupValues[2].toDoubleOrNull()
            if (lat != null && lon != null) pts.add(LatLon(lat, lon))
        }
        if (pts.isEmpty()) {
            val rx2 = Regex("""lon\s*=\s*["']([-0-9.]+)["'][^>]*lat\s*=\s*["']([-0-9.]+)["']""")
            for (m in rx2.findAll(xml)) {
                val lon = m.groupValues[1].toDoubleOrNull()
                val lat = m.groupValues[2].toDoubleOrNull()
                if (lat != null && lon != null) pts.add(LatLon(lat, lon))
            }
        }
        return pts
    }
}
""")

# 7. Экспортёры .fit + .gpx и Bluetooth-передача на телефон
write_file("app/src/main/java/com/skitracker/wear/Exporters.kt", r"""package com.skitracker.wear

import android.content.Context
import com.google.android.gms.tasks.Tasks
import com.google.android.gms.wearable.ChannelClient
import com.google.android.gms.wearable.Wearable
import com.google.android.gms.wearable.WearableListenerService
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import kotlin.math.roundToInt
import kotlin.math.roundToLong

object FitWriter {
    private const val FIT_EPOCH_SEC = 631065600L
    private val CRC_TABLE = intArrayOf(
        0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
        0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400
    )

    private fun crc16(data: ByteArray, offset: Int, len: Int): Int {
        var crc = 0
        for (i in offset until offset + len) {
            val b = data[i].toInt() and 0xFF
            var tmp = CRC_TABLE[crc and 0xF]
            crc = (crc ushr 4) and 0x0FFF
            crc = crc xor tmp xor CRC_TABLE[b and 0xF]
            tmp = CRC_TABLE[crc and 0xF]
            crc = (crc ushr 4) and 0x0FFF
            crc = crc xor tmp xor CRC_TABLE[(b ushr 4) and 0xF]
        }
        return crc and 0xFFFF
    }

    private fun ByteArrayOutputStream.u8(v: Int) = write(v and 0xFF)
    private fun ByteArrayOutputStream.u16(v: Int) {
        write(v and 0xFF)
        write((v ushr 8) and 0xFF)
    }
    private fun ByteArrayOutputStream.u32(v: Long) {
        write((v and 0xFF).toInt())
        write(((v ushr 8) and 0xFF).toInt())
        write(((v ushr 16) and 0xFF).toInt())
        write(((v ushr 24) and 0xFF).toInt())
    }
    private fun ByteArrayOutputStream.s32(v: Int) = u32(v.toLong())

    private fun fitTime(ms: Long): Long = ((ms / 1000L) - FIT_EPOCH_SEC).coerceAtLeast(0L)
    private fun degToSemi(deg: Double): Int {
        if (deg.isNaN() || deg == 0.0) return 0x7FFFFFFF
        return (deg * (2147483648.0 / 180.0)).roundToInt()
    }

    private fun ByteArrayOutputStream.defMsg(localNum: Int, globalNum: Int, fields: Array<IntArray>) {
        u8(0x40 or (localNum and 0x0F))
        u8(0) // reserved
        u8(0) // little endian
        u16(globalNum)
        u8(fields.size)
        for (f in fields) {
            u8(f[0]); u8(f[1]); u8(f[2])
        }
    }

    fun build(summary: WorkoutSummary, points: List<TrackPoint>): ByteArray {
        val body = ByteArrayOutputStream()
        val startFit = fitTime(summary.startMs)
        val endMs = if (points.isNotEmpty()) points.last().tMs else (summary.startMs + summary.elapsedMs)
        val endFit = fitTime(endMs)

        // 0: file_id (global 0)
        body.defMsg(0, 0, arrayOf(
            intArrayOf(0, 1, 0x00), intArrayOf(1, 2, 0x84), intArrayOf(2, 2, 0x84),
            intArrayOf(3, 4, 0x8C), intArrayOf(4, 4, 0x86)
        ))
        body.u8(0)
        body.u8(4) // activity
        body.u16(255) // development
        body.u16(1)
        body.u32(123456L)
        body.u32(startFit)

        // 1: event (global 21)
        body.defMsg(1, 21, arrayOf(
            intArrayOf(253, 4, 0x86), intArrayOf(0, 1, 0x00), intArrayOf(1, 1, 0x00), intArrayOf(4, 1, 0x02)
        ))
        body.u8(1); body.u32(startFit); body.u8(0); body.u8(0); body.u8(0) // timer start

        // 2: record (global 20)
        body.defMsg(2, 20, arrayOf(
            intArrayOf(253, 4, 0x86), intArrayOf(0, 4, 0x85), intArrayOf(1, 4, 0x85),
            intArrayOf(5, 4, 0x86), intArrayOf(78, 4, 0x86), intArrayOf(73, 4, 0x86),
            intArrayOf(3, 1, 0x02), intArrayOf(4, 1, 0x02)
        ))
        for (p in points) {
            body.u8(2)
            body.u32(fitTime(p.tMs))
            body.s32(degToSemi(p.lat))
            body.s32(degToSemi(p.lon))
            body.u32((p.distM * 100.0).roundToLong().coerceAtLeast(0L))
            val altRaw = if (p.altM.isNaN()) 0xFFFFFFFFL else ((p.altM + 500.0) * 5.0).roundToLong().coerceAtLeast(0L)
            body.u32(altRaw)
            body.u32((p.speedMs * 1000.0).roundToLong().coerceAtLeast(0L))
            body.u8(if (p.hr in 1..254) p.hr else 0xFF)
            body.u8(if (p.cad in 1..254) p.cad else 0xFF)
        }

        // event stop_all
        body.u8(1); body.u32(endFit); body.u8(0); body.u8(4); body.u8(0)

        val distCm = (summary.distM * 100.0).roundToLong().coerceAtLeast(0L)
        val avgHr = if (summary.avgHr in 1..254) summary.avgHr else 0xFF
        val maxHr = if (summary.maxHr in 1..254) summary.maxHr else 0xFF
        val asc = summary.ascentM.roundToInt().coerceIn(0, 65000)
        val desc = summary.descentM.roundToInt().coerceIn(0, 65000)

        // 3: lap (global 19)
        body.defMsg(3, 19, arrayOf(
            intArrayOf(253, 4, 0x86), intArrayOf(2, 4, 0x86), intArrayOf(7, 4, 0x86),
            intArrayOf(8, 4, 0x86), intArrayOf(9, 4, 0x86), intArrayOf(15, 1, 0x02),
            intArrayOf(16, 1, 0x02), intArrayOf(21, 2, 0x84), intArrayOf(22, 2, 0x84), intArrayOf(25, 1, 0x00)
        ))
        body.u8(3); body.u32(endFit); body.u32(startFit)
        body.u32(summary.elapsedMs); body.u32(summary.activeMs); body.u32(distCm)
        body.u8(avgHr); body.u8(maxHr); body.u16(asc); body.u16(desc); body.u8(summary.sport.fitCode)

        // 4: session (global 18)
        body.defMsg(4, 18, arrayOf(
            intArrayOf(253, 4, 0x86), intArrayOf(2, 4, 0x86), intArrayOf(5, 1, 0x00), intArrayOf(6, 1, 0x00),
            intArrayOf(7, 4, 0x86), intArrayOf(8, 4, 0x86), intArrayOf(9, 4, 0x86),
            intArrayOf(16, 1, 0x02), intArrayOf(17, 1, 0x02), intArrayOf(22, 2, 0x84), intArrayOf(23, 2, 0x84),
            intArrayOf(25, 2, 0x84), intArrayOf(26, 2, 0x84)
        ))
        body.u8(4); body.u32(endFit); body.u32(startFit); body.u8(summary.sport.fitCode); body.u8(0)
        body.u32(summary.elapsedMs); body.u32(summary.activeMs); body.u32(distCm)
        body.u8(avgHr); body.u8(maxHr); body.u16(asc); body.u16(desc); body.u16(0); body.u16(1)

        // 5: activity (global 34)
        body.defMsg(5, 34, arrayOf(
            intArrayOf(253, 4, 0x86), intArrayOf(0, 4, 0x86), intArrayOf(1, 2, 0x84),
            intArrayOf(2, 1, 0x00), intArrayOf(3, 1, 0x00), intArrayOf(4, 1, 0x00)
        ))
        body.u8(5); body.u32(endFit); body.u32(summary.activeMs); body.u16(1); body.u8(0); body.u8(26); body.u8(1)

        val dataBytes = body.toByteArray()
        val header = ByteArrayOutputStream()
        header.u8(14)
        header.u8(0x20)
        header.u16(2132)
        header.u32(dataBytes.size.toLong())
        header.write(".FIT".toByteArray(Charsets.US_ASCII))
        val hdr12 = header.toByteArray()
        header.u16(crc16(hdr12, 0, 12))
        val fullHdr = header.toByteArray()

        val out = ByteArrayOutputStream(fullHdr.size + dataBytes.size + 2)
        out.write(fullHdr)
        out.write(dataBytes)
        val combined = out.toByteArray()
        out.u16(crc16(combined, 0, combined.size))
        return out.toByteArray()
    }
}

object GpxWriter {
    fun build(summary: WorkoutSummary, points: List<TrackPoint>): ByteArray {
        val df = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
            timeZone = TimeZone.getTimeZone("UTC")
        }
        val sb = StringBuilder(points.size * 140 + 512)
        sb.append("""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="SkiTracker" xmlns="http://www.topografix.com/GPX/1/1" xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1">
<trk><name>${summary.sport.title}</name><type>${summary.sport.name}</type><trkseg>
""")
        for (p in points) {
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
    fun fileNameFor(s: WorkoutSummary, ext: String): String {
        val df = SimpleDateFormat("yyyyMMdd_HHmm", Locale.US)
        return "${s.sport.name.lowercase(Locale.US)}_${df.format(Date(s.startMs))}.$ext"
    }

    fun sendToPhone(ctx: Context, s: WorkoutSummary, asGpx: Boolean, onDone: (Boolean, String) -> Unit) {
        Thread {
            try {
                val pts = WorkoutStore.loadWorkoutPoints(ctx, s.id)
                val ext = if (asGpx) "gpx" else "fit"
                val bytes = if (asGpx) GpxWriter.build(s, pts) else FitWriter.build(s, pts)
                val fname = fileNameFor(s, ext)
                val nodes = Tasks.await(Wearable.getNodeClient(ctx).connectedNodes)
                if (nodes.isEmpty()) {
                    onDone(false, "Телефон не подключен")
                    return@Thread
                }
                val cc = Wearable.getChannelClient(ctx)
                for (n in nodes) {
                    val ch = Tasks.await(cc.openChannel(n.id, "/skitracker/$ext/$fname"))
                    Tasks.await(cc.getOutputStream(ch)).use { out ->
                        out.write(bytes)
                        out.flush()
                    }
                    try { Tasks.await(cc.close(ch)) } catch (_: Exception) {}
                }
                if (!asGpx) WorkoutStore.markSynced(ctx, s.id)
                onDone(true, "Отправлено: $fname")
            } catch (e: Exception) {
                onDone(false, e.message ?: "Ошибка Bluetooth")
            }
        }.start()
    }
}

class WatchGpxListenerService : WearableListenerService() {
    override fun onChannelOpened(channel: ChannelClient.Channel) {
        if (!channel.path.startsWith("/skitracker/gpx/")) return
        val name = channel.path.substringAfterLast('/').ifEmpty { "route.gpx" }
        val safeName = if (name.endsWith(".gpx", true)) name else "$name.gpx"
        val cc = Wearable.getChannelClient(this)
        Thread {
            try {
                val bytes = Tasks.await(cc.getInputStream(channel)).use { it.readBytes() }
                try { Tasks.await(cc.close(channel)) } catch (_: Exception) {}
                if (bytes.isNotEmpty()) {
                    File(WorkoutStore.routesDir(this), safeName).writeBytes(bytes)
                }
            } catch (_: Exception) {
                try { cc.close(channel) } catch (_: Exception) {}
            }
        }.start()
    }
}
""")

# 8. Фоновый сервис записи (GPS, прогрев, барометр, пульс, каденс, автопауза, OngoingActivity)
write_file("app/src/main/java/com/skitracker/wear/TrackerService.kt", r"""package com.skitracker.wear

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.wear.ongoing.OngoingActivity
import androidx.wear.ongoing.Status
import java.util.ArrayDeque
import kotlin.math.abs

object TrackerState {
    @Volatile var isWarmingUp = false
    @Volatile var isRecording = false
    @Volatile var isPaused = false
    @Volatile var isAutoPaused = false

    @Volatile var sport: SportType = SportType.SKI_XC
    @Volatile var useKmh: Boolean = false
    @Volatile var autoPauseEnabled: Boolean = false
    @Volatile var preloadedRoute: PreloadedRoute? = null

    @Volatile var gpsLocked = false
    @Volatile var gpsAccuracyM: Float = 999f
    @Volatile var curLat: Double = Double.NaN
    @Volatile var curLon: Double = Double.NaN
    @Volatile var curBearing: Float = 0f
    @Volatile var curAltM: Double = Double.NaN

    @Volatile var curHr: Int = 0
    @Volatile var curCad: Int = 0
    @Volatile var curSpeedMs: Float = 0f
    @Volatile var distM: Double = 0.0
    @Volatile var activeMs: Long = 0L
    @Volatile var startMs: Long = 0L
    @Volatile var ascentM: Double = 0.0
    @Volatile var descentM: Double = 0.0

    val zoneSec = IntArray(5)
    val points = ArrayList<TrackPoint>()
    var onUpdate: (() -> Unit)? = null
}

class TrackerService : Service(), LocationListener, SensorEventListener {

    companion object {
        const val ACT_WARMUP = "ACT_WARMUP"
        const val ACT_STOP_WARMUP = "ACT_STOP_WARMUP"
        const val ACT_START = "ACT_START"
        const val ACT_PAUSE = "ACT_PAUSE"
        const val ACT_RESUME = "ACT_RESUME"
        const val ACT_FINISH = "ACT_FINISH"
        private const val NOTIF_ID = 42
        private const val CH_ID = "skitracker_fg"

        fun sendAction(ctx: Context, action: String) {
            val i = Intent(ctx, TrackerService::class.java).setAction(action)
            if (action == ACT_START) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) ctx.startForegroundService(i)
                else ctx.startService(i)
            } else {
                ctx.startService(i)
            }
        }
    }

    private lateinit var locMgr: LocationManager
    private lateinit var sensorMgr: SensorManager
    private var wakeLock: PowerManager.WakeLock? = null
    private val handler = Handler(Looper.getMainLooper())

    private var lastGpsLoc: Location? = null
    private var lastBaroAlt: Double = Double.NaN
    private var baroRefAlt: Double = Double.NaN
    private var baroOffsetM: Double = 0.0
    private var baroCalibrated = false

    private val stepTimes = ArrayDeque<Long>()
    private val speedSamples = ArrayDeque<Pair<Long, Double>>()
    private var lowSpeedSec = 0
    private var lastTickMs = 0L

    private val tickRunnable = object : Runnable {
        override fun run() {
            if (!TrackerState.isRecording) return
            val now = System.currentTimeMillis()
            val dt = (now - lastTickMs).coerceIn(200L, 3000L)
            lastTickMs = now

            // Каденс за последние 15 сек
            while (stepTimes.isNotEmpty() && now - stepTimes.first() > 15000L) stepTimes.removeFirst()
            TrackerState.curCad = if (stepTimes.size >= 2) (stepTimes.size * 4) else 0

            // Сглаженная скорость за последние 8 сек
            while (speedSamples.size > 1 && now - speedSamples.first().first > 8000L) speedSamples.removeFirst()
            if (speedSamples.size >= 2) {
                val dDist = speedSamples.last().second - speedSamples.first().second
                val dT = (speedSamples.last().first - speedSamples.first().first) / 1000.0
                TrackerState.curSpeedMs = if (dT > 0.5) (dDist / dT).toFloat().coerceAtLeast(0f) else 0f
            } else {
                TrackerState.curSpeedMs = 0f
            }

            // Автопауза
            if (TrackerState.autoPauseEnabled && !TrackerState.isPaused && TrackerState.gpsLocked) {
                if (TrackerState.curSpeedMs < 0.45f) {
                    lowSpeedSec++
                    if (lowSpeedSec >= 5) TrackerState.isAutoPaused = true
                } else {
                    lowSpeedSec = 0
                    TrackerState.isAutoPaused = false
                }
            } else {
                TrackerState.isAutoPaused = false
            }

            if (!TrackerState.isPaused && !TrackerState.isAutoPaused) {
                TrackerState.activeMs += dt
                val z = HrZones.zoneOf(TrackerState.curHr)
                if (z in 1..5) TrackerState.zoneSec[z - 1] += (dt / 1000L).toInt().coerceAtLeast(1)

                val p = TrackPoint(
                    tMs = now,
                    lat = TrackerState.curLat,
                    lon = TrackerState.curLon,
                    altM = TrackerState.curAltM,
                    hr = TrackerState.curHr,
                    cad = TrackerState.curCad,
                    speedMs = TrackerState.curSpeedMs,
                    distM = TrackerState.distM
                )
                synchronized(TrackerState.points) { TrackerState.points.add(p) }
                WorkoutStore.appendDraftPoint(
                    this@TrackerService, p, TrackerState.activeMs,
                    TrackerState.ascentM, TrackerState.descentM, TrackerState.zoneSec
                )
            }

            TrackerState.onUpdate?.invoke()
            handler.postDelayed(this, 1000L)
        }
    }

    override fun onCreate() {
        super.onCreate()
        locMgr = getSystemService(Context.LOCATION_SERVICE) as LocationManager
        sensorMgr = getSystemService(Context.SENSOR_SERVICE) as SensorManager
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACT_WARMUP -> beginWarmup()
            ACT_STOP_WARMUP -> if (!TrackerState.isRecording) stopEverything()
            ACT_START -> beginRecording()
            ACT_PAUSE -> {
                TrackerState.isPaused = true
                TrackerState.onUpdate?.invoke()
            }
            ACT_RESUME -> {
                TrackerState.isPaused = false
                TrackerState.isAutoPaused = false
                lastTickMs = System.currentTimeMillis()
                TrackerState.onUpdate?.invoke()
            }
            ACT_FINISH -> finishAndSave()
        }
        return START_STICKY
    }

    private fun beginWarmup() {
        if (TrackerState.isRecording) return
        TrackerState.isWarmingUp = true
        registerSensors()
    }

    private fun beginRecording() {
        if (TrackerState.isRecording) return
        startForegroundSafe()
        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "SkiTracker::Rec").apply {
            acquire(6 * 60 * 60 * 1000L)
        }

        TrackerState.isRecording = true
        TrackerState.isWarmingUp = false
        TrackerState.isPaused = false
        TrackerState.isAutoPaused = false
        TrackerState.startMs = System.currentTimeMillis()
        TrackerState.activeMs = 0L
        TrackerState.distM = 0.0
        TrackerState.ascentM = 0.0
        TrackerState.descentM = 0.0
        TrackerState.curSpeedMs = 0f
        TrackerState.zoneSec.fill(0)
        synchronized(TrackerState.points) { TrackerState.points.clear() }
        lastGpsLoc = null
        baroCalibrated = false
        baroRefAlt = Double.NaN
        stepTimes.clear()
        speedSamples.clear()
        lowSpeedSec = 0

        WorkoutStore.startDraft(this, TrackerState.sport, TrackerState.startMs)
        registerSensors()
        lastTickMs = System.currentTimeMillis()
        handler.removeCallbacks(tickRunnable)
        handler.postDelayed(tickRunnable, 1000L)
        TrackerState.onUpdate?.invoke()
    }

    private fun finishAndSave() {
        handler.removeCallbacks(tickRunnable)
        val ptsCopy = synchronized(TrackerState.points) { TrackerState.points.toList() }
        val now = System.currentTimeMillis()
        val elapsed = (now - TrackerState.startMs).coerceAtLeast(TrackerState.activeMs)
        val hrs = ptsCopy.map { it.hr }.filter { it > 0 }
        val summary = WorkoutSummary(
            id = "w_${TrackerState.startMs}",
            startMs = TrackerState.startMs,
            elapsedMs = elapsed,
            activeMs = TrackerState.activeMs.coerceAtLeast(1000L),
            distM = TrackerState.distM,
            avgHr = if (hrs.isNotEmpty()) hrs.average().toInt() else 0,
            maxHr = hrs.maxOrNull() ?: 0,
            ascentM = TrackerState.ascentM,
            descentM = TrackerState.descentM,
            sport = TrackerState.sport,
            synced = false,
            zoneSec = TrackerState.zoneSec.copyOf()
        )
        WorkoutStore.saveWorkout(this, summary, ptsCopy)
        WorkoutStore.clearDraft(this)

        TrackerState.isRecording = false
        TrackerState.isPaused = false
        TrackerState.isAutoPaused = false
        stopEverything()

        // Автоматическая отправка .fit на телефон по Bluetooth
        WatchTransfer.sendToPhone(this, summary, false) { _, _ ->
            TrackerState.onUpdate?.invoke()
        }
        TrackerState.onUpdate?.invoke()
    }

    private fun stopEverything() {
        handler.removeCallbacks(tickRunnable)
        try { locMgr.removeUpdates(this) } catch (_: Exception) {}
        try { sensorMgr.unregisterListener(this) } catch (_: Exception) {}
        TrackerState.isWarmingUp = false
        wakeLock?.let { if (it.isHeld) it.release() }
        wakeLock = null
        try { stopForeground(STOP_FOREGROUND_REMOVE) } catch (_: Exception) {}
        stopSelf()
    }

    private fun registerSensors() {
        try { locMgr.removeUpdates(this) } catch (_: Exception) {}
        try { sensorMgr.unregisterListener(this) } catch (_: Exception) {}

        val hasLoc = checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (hasLoc && locMgr.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            try {
                locMgr.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0.5f, this)
            } catch (_: SecurityException) {}
        }
        if (checkSelfPermission(Manifest.permission.BODY_SENSORS) == PackageManager.PERMISSION_GRANTED) {
            sensorMgr.getDefaultSensor(Sensor.TYPE_HEART_RATE)?.let {
                sensorMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL)
            }
        }
        sensorMgr.getDefaultSensor(Sensor.TYPE_PRESSURE)?.let {
            sensorMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL)
        }
        if (checkSelfPermission(Manifest.permission.ACTIVITY_RECOGNITION) == PackageManager.PERMISSION_GRANTED) {
            sensorMgr.getDefaultSensor(Sensor.TYPE_STEP_DETECTOR)?.let {
                sensorMgr.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL)
            }
        }
    }

    private fun startForegroundSafe() {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            nm.createNotificationChannel(
                NotificationChannel(CH_ID, "Запись тренировки", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val openIntent = Intent(this, MainActivity::class.java)
        val pi = PendingIntent.getActivity(this, 0, openIntent, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val builder = NotificationCompat.Builder(this, CH_ID)
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentTitle(TrackerState.sport.title)
            .setContentText("Идёт запись")
            .setOngoing(true)
            .setCategory(NotificationCompat.CATEGORY_WORKOUT)
            .setContentIntent(pi)

        try {
            val oa = OngoingActivity.Builder(applicationContext, NOTIF_ID, builder)
                .setStaticIcon(R.drawable.ic_launcher)
                .setTouchIntent(pi)
                .setStatus(Status.Builder().addTemplate(TrackerState.sport.title).build())
                .build()
            oa.apply(applicationContext)
        } catch (_: Exception) {}

        var fgsType = 0
        if (Build.VERSION.SDK_INT >= 34) {
            if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED ||
                checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
            ) {
                fgsType = fgsType or ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION
            }
            if (checkSelfPermission(Manifest.permission.BODY_SENSORS) == PackageManager.PERMISSION_GRANTED ||
                checkSelfPermission(Manifest.permission.ACTIVITY_RECOGNITION) == PackageManager.PERMISSION_GRANTED
            ) {
                fgsType = fgsType or ServiceInfo.FOREGROUND_SERVICE_TYPE_HEALTH
            }
        }
        ServiceCompat.startForeground(this, NOTIF_ID, builder.build(), fgsType)
    }

    override fun onLocationChanged(loc: Location) {
        TrackerState.gpsAccuracyM = loc.accuracy
        val good = loc.accuracy <= 28f
        TrackerState.gpsLocked = good
        if (!good) {
            TrackerState.onUpdate?.invoke()
            return
        }

        TrackerState.curLat = loc.latitude
        TrackerState.curLon = loc.longitude
        if (loc.hasBearing() && loc.speed > 0.8f) TrackerState.curBearing = loc.bearing

        if (loc.hasAltitude()) {
            if (!baroCalibrated && !lastBaroAlt.isNaN()) {
                baroOffsetM = loc.altitude - lastBaroAlt
                baroCalibrated = true
                baroRefAlt = loc.altitude
            }
            if (lastBaroAlt.isNaN()) TrackerState.curAltM = loc.altitude
        }

        if (TrackerState.isRecording && !TrackerState.isPaused) {
            val prev = lastGpsLoc
            if (prev != null) {
                val d = prev.distanceTo(loc).toDouble()
                val dtSec = ((loc.time - prev.time) / 1000.0).coerceAtLeast(0.5)
                val spd = d / dtSec
                // Фильтр выбросов и дрейфа на месте
                if (d >= 1.8 && spd < 25.0) {
                    if (!TrackerState.isAutoPaused) {
                        TrackerState.distM += d
                        speedSamples.addLast(System.currentTimeMillis() to TrackerState.distM)
                    }
                    lastGpsLoc = loc
                }
            } else {
                lastGpsLoc = loc
                speedSamples.addLast(System.currentTimeMillis() to TrackerState.distM)
            }
        }
        TrackerState.onUpdate?.invoke()
    }

    override fun onSensorChanged(event: SensorEvent) {
        when (event.sensor.type) {
            Sensor.TYPE_HEART_RATE -> {
                val v = event.values[0].toInt()
                if (v in 30..235) TrackerState.curHr = v
            }
            Sensor.TYPE_PRESSURE -> {
                val rawAlt = SensorManager.getAltitude(SensorManager.PRESSURE_STANDARD_ATMOSPHERE, event.values[0]).toDouble()
                lastBaroAlt = rawAlt
                val alt = if (baroCalibrated) rawAlt + baroOffsetM else rawAlt
                TrackerState.curAltM = alt
                if (TrackerState.isRecording && !TrackerState.isPaused && !TrackerState.isAutoPaused) {
                    if (baroRefAlt.isNaN()) {
                        baroRefAlt = alt
                    } else {
                        val diff = alt - baroRefAlt
                        // Гистерезис 2.5 м, чтобы не накручивало шум на равнине
                        if (abs(diff) >= 2.5) {
                            if (diff > 0) TrackerState.ascentM += diff else TrackerState.descentM += -diff
                            baroRefAlt = alt
                        }
                    }
                }
            }
            Sensor.TYPE_STEP_DETECTOR -> {
                if (TrackerState.isRecording && !TrackerState.isPaused) {
                    stepTimes.addLast(System.currentTimeMillis())
                }
            }
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
}
""")
# 9. Главный экран часов (:app MainActivity.kt — весь Canvas UI + AOD + Коронка + Кнопка)
write_file("app/src/main/java/com/skitracker/wear/MainActivity.kt", r"""package com.skitracker.wear

import android.Manifest
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.view.GestureDetector
import android.view.HapticFeedbackConstants
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.wear.ambient.AmbientLifecycleObserver
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class MainActivity : ComponentActivity() {

    private enum class Screen {
        SPORTS_LIST, HISTORY_LIST, START_GO, SETTINGS, HISTORY_DETAIL, WORKOUT
    }

    private var screen = Screen.SPORTS_LIST
    private var workoutPage = 1       // 0 = Пауза, 1 = Цифры, 2 = Карта
    private var workoutSubPage = 0    // 0 = Главный, 1 = Доп. метрики
    private var historySubPage = 0    // 0 = Трек + итоги, 1 = Зоны + экспорт + удалить

    private var workouts: List<WorkoutSummary> = emptyList()
    private var routes: List<PreloadedRoute> = emptyList()
    private var selectedWorkout: WorkoutSummary? = null
    private var selectedWorkoutPts: List<TrackPoint> = emptyList()
    private var historyScrollIdx = 0
    private var deleteConfirmUntilMs = 0L

    private val zoomStepsM = floatArrayOf(80f, 150f, 250f, 500f, 1000f, 2000f)
    private var zoomIdx = 2           // 250 м по умолчанию

    private var isAmbient = false
    private var lastAmbientMapMs = 0L
    private var cachedBattery = 100
    private var lastBatteryMs = 0L

    private lateinit var rootView: TrackerCanvasView
    private lateinit var ambientObserver: AmbientLifecycleObserver

    private val timeFmt = SimpleDateFormat("HH:mm", Locale.getDefault())
    private val dateFmt = SimpleDateFormat("d MMM", Locale("ru"))

    private val ambientCallback = object : AmbientLifecycleObserver.AmbientLifecycleCallback {
        override fun onEnterAmbient(ambientDetails: AmbientLifecycleObserver.AmbientDetails) {
            isAmbient = true
            lastAmbientMapMs = System.currentTimeMillis()
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            rootView.invalidate()
        }

        override fun onUpdateAmbient() {
            lastAmbientMapMs = System.currentTimeMillis()
            rootView.invalidate()
        }

        override fun onExitAmbient() {
            isAmbient = false
            rootView.invalidate()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        ambientObserver = AmbientLifecycleObserver(this, mainExecutor, ambientCallback)
        lifecycle.addObserver(ambientObserver)

        rootView = TrackerCanvasView(this)
        setContentView(rootView)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                when (screen) {
                    Screen.WORKOUT -> {
                        // Во время записи кнопка "Назад" не закрывает тренировку
                        workoutPage = 0
                        rootView.invalidate()
                    }
                    Screen.SETTINGS -> {
                        screen = Screen.START_GO
                        rootView.invalidate()
                    }
                    Screen.START_GO -> {
                        TrackerService.sendAction(this@MainActivity, TrackerService.ACT_STOP_WARMUP)
                        screen = Screen.SPORTS_LIST
                        rootView.invalidate()
                    }
                    Screen.HISTORY_DETAIL -> {
                        screen = Screen.HISTORY_LIST
                        rootView.invalidate()
                    }
                    Screen.HISTORY_LIST -> {
                        screen = Screen.SPORTS_LIST
                        rootView.invalidate()
                    }
                    Screen.SPORTS_LIST -> finish()
                }
            }
        })

        TrackerState.onUpdate = {
            runOnUiThread {
                if (TrackerState.isRecording && screen != Screen.WORKOUT) {
                    screen = Screen.WORKOUT
                }
                if (isAmbient && screen == Screen.WORKOUT && workoutPage == 2) {
                    val now = System.currentTimeMillis()
                    if (now - lastAmbientMapMs >= 10_000L) {
                        lastAmbientMapMs = now
                        rootView.invalidate()
                    }
                } else {
                    rootView.invalidate()
                }
            }
        }

        requestMissingPermissions()
        refreshLists()
        if (TrackerState.isRecording) {
            screen = Screen.WORKOUT
        } else if (WorkoutStore.hasDraft(this)) {
            showDraftRecoveryDialog()
        }
    }

    override fun onResume() {
        super.onResume()
        refreshLists()
        if (TrackerState.isRecording) screen = Screen.WORKOUT
        rootView.requestFocus()
        rootView.invalidate()
    }

    override fun onDestroy() {
        if (TrackerState.onUpdate != null) TrackerState.onUpdate = null
        if (!TrackerState.isRecording && TrackerState.isWarmingUp) {
            TrackerService.sendAction(this, TrackerService.ACT_STOP_WARMUP)
        }
        super.onDestroy()
    }

    // Перехват нижней аппаратной кнопки (KEYCODE_STEM_1) для быстрого прыжка Цифры <-> Карта
    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_STEM_1 && screen == Screen.WORKOUT) {
            workoutPage = if (workoutPage == 2) 1 else 2
            workoutSubPage = 0
            rootView.invalidate()
            return true
        }
        return super.onKeyDown(keyCode, event)
    }

    private fun refreshLists() {
        workouts = WorkoutStore.listWorkouts(this)
        routes = WorkoutStore.listRoutes(this)
        selectedWorkout?.let { cur ->
            selectedWorkout = workouts.firstOrNull { it.id == cur.id }
        }
    }

    private fun requestMissingPermissions() {
        val perms = ArrayList<String>()
        fun check(p: String) {
            if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) perms.add(p)
        }
        check(Manifest.permission.ACCESS_FINE_LOCATION)
        check(Manifest.permission.BODY_SENSORS)
        check(Manifest.permission.ACTIVITY_RECOGNITION)
        if (Build.VERSION.SDK_INT >= 33) check(Manifest.permission.POST_NOTIFICATIONS)
        if (perms.isNotEmpty()) requestPermissions(perms.toTypedArray(), 200)
    }

    private fun showDraftRecoveryDialog() {
        AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_NoActionBar)
            .setTitle("Незавершённая запись")
            .setMessage("Найдена прерванная тренировка. Сохранить её в историю?")
            .setPositiveButton("Сохранить") { _, _ ->
                val w = WorkoutStore.recoverDraftAsWorkout(this)
                refreshLists()
                if (w != null) {
                    Toast.makeText(this, "Сохранено: ${fmtDist(w.distM)} км", Toast.LENGTH_SHORT).show()
                }
                rootView.invalidate()
            }
            .setNegativeButton("Удалить") { _, _ ->
                WorkoutStore.clearDraft(this)
            }
            .show()
    }

    private fun openSystemPlayer() {
        val intents = listOf(
            Intent("com.google.android.wearable.action.MEDIA_CONTROLS"),
            Intent.makeMainSelectorActivity(Intent.ACTION_MAIN, Intent.CATEGORY_APP_MUSIC)
        )
        for (i in intents) {
            try {
                startActivity(i)
                return
            } catch (_: Exception) {}
        }
        Toast.makeText(this, "Плеер не найден", Toast.LENGTH_SHORT).show()
    }

    private fun getBatteryPct(): Int {
        val now = System.currentTimeMillis()
        if (now - lastBatteryMs > 30_000L) {
            lastBatteryMs = now
            val bm = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
            val v = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
            if (v in 1..100) cachedBattery = v
        }
        return cachedBattery
    }

    private fun fmtDur(ms: Long): String {
        val sec = (ms / 1000L).coerceAtLeast(0L)
        val h = sec / 3600
        val m = (sec % 3600) / 60
        val s = sec % 60
        return if (h > 0) String.format(Locale.US, "%d:%02d:%02d", h, m, s)
        else String.format(Locale.US, "%02d:%02d", m, s)
    }

    private fun fmtDist(m: Double): String = String.format(Locale.US, "%.2f", m / 1000.0)

    private fun fmtPaceOrSpeed(speedMs: Float, useKmh: Boolean): String {
        if (speedMs < 0.25f) return if (useKmh) "0.0" else "--:--"
        return if (useKmh) {
            String.format(Locale.US, "%.1f", speedMs * 3.6f)
        } else {
            val secPerKm = (1000f / speedMs).roundToInt().coerceAtMost(3599)
            String.format(Locale.US, "%d:%02d", secPerKm / 60, secPerKm % 60)
        }
    }

    private fun avgSpeedMs(distM: Double, activeMs: Long): Float {
        if (activeMs < 2000L || distM < 5.0) return 0f
        return (distM / (activeMs / 1000.0)).toFloat()
    }

    private inner class TrackerCanvasView(context: Context) : View(context) {

        private val pFill = Paint(Paint.ANTI_ALIAS_FLAG)
        private val pStroke = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
        }
        private val pText = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.CENTER
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }
        private val pSub = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.CENTER
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
        }

        private val arcRect = RectF()
        private val pillRect = RectF()
        private val stopBtnRect = RectF()
        private val pauseBtnRect = RectF()
        private val playerBtnRect = RectF()
        private val goBtnRect = RectF()
        private val gearBtnRect = RectF()
        private val rowRects = Array(4) { RectF() }
        private val pathTmp = Path()

        init {
            isFocusable = true
            isFocusableInTouchMode = true
        }

        private val detector = GestureDetector(context, object : GestureDetector.SimpleOnGestureListener() {
            override fun onDown(e: MotionEvent): Boolean = true

            override fun onSingleTapUp(e: MotionEvent): Boolean {
                handleTap(e.x, e.y)
                return true
            }

            override fun onLongPress(e: MotionEvent) {
                if (screen == Screen.WORKOUT && workoutPage == 0 && stopBtnRect.contains(e.x, e.y)) {
                    performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
                    TrackerService.sendAction(this@MainActivity, TrackerService.ACT_FINISH)
                    refreshLists()
                    screen = Screen.HISTORY_LIST
                    Toast.makeText(this@MainActivity, "Сохранено и отправляется .fit", Toast.LENGTH_SHORT).show()
                    invalidate()
                }
            }

            override fun onFling(e1: MotionEvent?, e2: MotionEvent, vx: Float, vy: Float): Boolean {
                if (e1 == null) return false
                val dx = e2.x - e1.x
                val dy = e2.y - e1.y
                if (abs(dx) > abs(dy) && abs(dx) > 45f) {
                    if (dx < 0) onSwipeLeft() else onSwipeRight()
                    return true
                } else if (abs(dy) > 45f) {
                    if (dy < 0) onScrollDown() else onScrollUp()
                    return true
                }
                return false
            }
        })

        override fun onTouchEvent(event: MotionEvent): Boolean {
            detector.onTouchEvent(event)
            return true
        }

        override fun onGenericMotionEvent(event: MotionEvent): Boolean {
            if (event.action == MotionEvent.ACTION_SCROLL && event.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
                val delta = -event.getAxisValue(MotionEvent.AXIS_SCROLL)
                if (delta > 0.05f) onRotaryStep(1)
                else if (delta < -0.05f) onRotaryStep(-1)
                return true
            }
            return super.onGenericMotionEvent(event)
        }

        private fun onRotaryStep(dir: Int) {
            if (screen == Screen.WORKOUT && workoutPage == 2) {
                zoomIdx = (zoomIdx + dir).coerceIn(0, zoomStepsM.lastIndex)
                invalidate()
            } else {
                if (dir > 0) onScrollDown() else onScrollUp()
            }
        }

        private fun onSwipeLeft() {
            when (screen) {
                Screen.SPORTS_LIST -> {
                    refreshLists()
                    historyScrollIdx = 0
                    screen = Screen.HISTORY_LIST
                }
                Screen.WORKOUT -> {
                    workoutPage = (workoutPage + 1).coerceAtMost(2)
                    workoutSubPage = 0
                }
                else -> {}
            }
            invalidate()
        }

        private fun onSwipeRight() {
            when (screen) {
                Screen.HISTORY_LIST -> screen = Screen.SPORTS_LIST
                Screen.START_GO -> {
                    TrackerService.sendAction(this@MainActivity, TrackerService.ACT_STOP_WARMUP)
                    screen = Screen.SPORTS_LIST
                }
                Screen.SETTINGS -> screen = Screen.START_GO
                Screen.HISTORY_DETAIL -> screen = Screen.HISTORY_LIST
                Screen.WORKOUT -> {
                    workoutPage = (workoutPage - 1).coerceAtLeast(0)
                    workoutSubPage = 0
                }
                else -> {}
            }
            invalidate()
        }

        private fun onScrollDown() {
            when (screen) {
                Screen.START_GO -> screen = Screen.SETTINGS
                Screen.HISTORY_LIST -> {
                    if (historyScrollIdx + 2 < workouts.size) historyScrollIdx++
                }
                Screen.HISTORY_DETAIL -> historySubPage = 1
                Screen.WORKOUT -> if (workoutPage == 1) workoutSubPage = 1
                else -> {}
            }
            invalidate()
        }

        private fun onScrollUp() {
            when (screen) {
                Screen.SETTINGS -> screen = Screen.START_GO
                Screen.HISTORY_LIST -> if (historyScrollIdx > 0) historyScrollIdx--
                Screen.HISTORY_DETAIL -> historySubPage = 0
                Screen.WORKOUT -> if (workoutPage == 1) workoutSubPage = 0
                else -> {}
            }
            invalidate()
        }

        private fun handleTap(x: Float, y: Float) {
            when (screen) {
                Screen.SPORTS_LIST -> {
                    val types = SportType.values()
                    for (i in types.indices) {
                        if (rowRects[i].contains(x, y)) {
                            TrackerState.sport = types[i]
                            TrackerState.useKmh = types[i].defaultKmh
                            refreshLists()
                            screen = Screen.START_GO
                            requestMissingPermissions()
                            TrackerService.sendAction(this@MainActivity, TrackerService.ACT_WARMUP)
                            invalidate()
                            return
                        }
                    }
                }
                Screen.HISTORY_LIST -> {
                    for (slot in 0 until 2) {
                        val idx = historyScrollIdx + slot
                        if (idx < workouts.size && rowRects[slot].contains(x, y)) {
                            val w = workouts[idx]
                            selectedWorkout = w
                            selectedWorkoutPts = WorkoutStore.loadWorkoutPoints(this@MainActivity, w.id)
                            historySubPage = 0
                            deleteConfirmUntilMs = 0L
                            screen = Screen.HISTORY_DETAIL
                            invalidate()
                            return
                        }
                    }
                }
                Screen.START_GO -> {
                    if (goBtnRect.contains(x, y)) {
                        workoutPage = 1
                        workoutSubPage = 0
                        screen = Screen.WORKOUT
                        TrackerService.sendAction(this@MainActivity, TrackerService.ACT_START)
                        invalidate()
                    } else if (gearBtnRect.contains(x, y)) {
                        screen = Screen.SETTINGS
                        invalidate()
                    }
                }
                Screen.SETTINGS -> {
                    if (rowRects[0].contains(x, y)) {
                        // Перебираем доступные GPX-треки (или сбрасываем)
                        refreshLists()
                        if (routes.isEmpty() && TrackerState.preloadedRoute == null) {
                            Toast.makeText(this@MainActivity, "Нет .gpx — отправьте с телефона", Toast.LENGTH_SHORT).show()
                        } else {
                            val curId = TrackerState.preloadedRoute?.id
                            val curIdx = routes.indexOfFirst { it.id == curId }
                            TrackerState.preloadedRoute = when {
                                curId == null && routes.isNotEmpty() -> routes[0]
                                curIdx in 0 until routes.lastIndex -> routes[curIdx + 1]
                                else -> null
                            }
                        }
                        invalidate()
                    } else if (rowRects[1].contains(x, y)) {
                        TrackerState.autoPauseEnabled = !TrackerState.autoPauseEnabled
                        invalidate()
                    } else if (rowRects[2].contains(x, y)) {
                        TrackerState.useKmh = !TrackerState.useKmh
                        invalidate()
                    }
                }
                Screen.HISTORY_DETAIL -> {
                    val w = selectedWorkout ?: return
                    if (historySubPage == 0) {
                        historySubPage = 1
                        invalidate()
                    } else {
                        if (rowRects[0].contains(x, y)) {
                            val r = WorkoutStore.routeFromWorkout(this@MainActivity, w)
                            if (r != null) {
                                TrackerState.preloadedRoute = r
                                Toast.makeText(this@MainActivity, "Выведено на карту", Toast.LENGTH_SHORT).show()
                            } else {
                                Toast.makeText(this@MainActivity, "Нет GPS-точек в записи", Toast.LENGTH_SHORT).show()
                            }
                        } else if (rowRects[1].contains(x, y)) {
                            Toast.makeText(this@MainActivity, "Отправка .fit...", Toast.LENGTH_SHORT).show()
                            WatchTransfer.sendToPhone(this@MainActivity, w, false) { ok, msg ->
                                runOnUiThread {
                                    refreshLists()
                                    Toast.makeText(this@MainActivity, msg, Toast.LENGTH_SHORT).show()
                                    if (ok) invalidate()
                                }
                            }
                        } else if (rowRects[2].contains(x, y)) {
                            Toast.makeText(this@MainActivity, "Отправка .gpx...", Toast.LENGTH_SHORT).show()
                            WatchTransfer.sendToPhone(this@MainActivity, w, true) { _, msg ->
                                runOnUiThread { Toast.makeText(this@MainActivity, msg, Toast.LENGTH_SHORT).show() }
                            }
                        } else if (rowRects[3].contains(x, y)) {
                            val now = System.currentTimeMillis()
                            if (now < deleteConfirmUntilMs) {
                                WorkoutStore.deleteWorkout(this@MainActivity, w.id)
                                refreshLists()
                                screen = Screen.HISTORY_LIST
                                Toast.makeText(this@MainActivity, "Удалено", Toast.LENGTH_SHORT).show()
                                invalidate()
                            } else {
                                deleteConfirmUntilMs = now + 3500L
                                Toast.makeText(this@MainActivity, "Нажмите ещё раз для удаления", Toast.LENGTH_SHORT).show()
                                invalidate()
                            }
                        }
                    }
                }
                Screen.WORKOUT -> {
                    if (workoutPage == 0) {
                        if (pauseBtnRect.contains(x, y)) {
                            if (TrackerState.isPaused) TrackerService.sendAction(this@MainActivity, TrackerService.ACT_RESUME)
                            else TrackerService.sendAction(this@MainActivity, TrackerService.ACT_PAUSE)
                            invalidate()
                        } else if (stopBtnRect.contains(x, y)) {
                            Toast.makeText(this@MainActivity, "Удерживайте для сохранения", Toast.LENGTH_SHORT).show()
                        } else if (playerBtnRect.contains(x, y)) {
                            openSystemPlayer()
                        }
                    }
                }
            }
        }

        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            canvas.drawColor(Color.BLACK)
            val s = min(width, height).toFloat()
            val cx = width / 2f
            val cy = height / 2f

            when (screen) {
                Screen.SPORTS_LIST -> drawSportsList(canvas, cx, cy, s)
                Screen.HISTORY_LIST -> drawHistoryList(canvas, cx, cy, s)
                Screen.START_GO -> drawStartGo(canvas, cx, cy, s)
                Screen.SETTINGS -> drawSettings(canvas, cx, cy, s)
                Screen.HISTORY_DETAIL -> drawHistoryDetail(canvas, cx, cy, s)
                Screen.WORKOUT -> {
                    when (workoutPage) {
                        0 -> drawPauseScreen(canvas, cx, cy, s)
                        1 -> if (workoutSubPage == 0 || isAmbient) drawMainDigits(canvas, cx, cy, s)
                             else drawExtraMetrics(canvas, cx, cy, s)
                        2 -> drawMapScreen(canvas, cx, cy, s)
                    }
                }
            }
        }

        // --- Общие векторные элементы ---
        private fun drawHeart(c: Canvas, x: Float, y: Float, sz: Float, col: Int) {
            pFill.color = col
            pathTmp.reset()
            pathTmp.moveTo(x, y + sz * 0.65f)
            pathTmp.cubicTo(x - sz, y - sz * 0.1f, x - sz * 0.9f, y - sz * 0.95f, x, y - sz * 0.3f)
            pathTmp.cubicTo(x + sz * 0.9f, y - sz * 0.95f, x + sz, y - sz * 0.1f, x, y + sz * 0.65f)
            c.drawPath(pathTmp, pFill)
        }

        private fun drawHDots(c: Canvas, cx: Float, y: Float, count: Int, active: Int, s: Float) {
            val step = s * 0.044f
            val startX = cx - (count - 1) * step / 2f
            for (i in 0 until count) {
                pFill.color = if (i == active) (if (isAmbient) 0xFF6B7280.toInt() else 0xFFF8FAFC.toInt()) else 0xFF3F4752.toInt()
                val r = if (i == active) s * 0.013f else s * 0.010f
                c.drawCircle(startX + i * step, y, r, pFill)
            }
        }

        private fun drawVDots(c: Canvas, cx: Float, cy: Float, rOffset: Float, active: Int, s: Float) {
            if (isAmbient) return
            val x = cx + rOffset
            val step = s * 0.045f
            for (i in 0 until 2) {
                pFill.color = if (i == active) 0xFFF8FAFC.toInt() else 0xFF4B5563.toInt()
                val rad = if (i == active) s * 0.012f else s * 0.009f
                c.drawCircle(x, cy - step / 2f + i * step, rad, pFill)
            }
        }

        // --- 1. Список видов спорта ---
        private fun drawSportsList(c: Canvas, cx: Float, cy: Float, s: Float) {
            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.048f
            c.drawText(timeFmt.format(Date()), cx, s * 0.12f, pSub)
            pText.color = Color.WHITE; pText.textSize = s * 0.058f
            c.drawText("Тренировки", cx, s * 0.20f, pText)

            val types = SportType.values()
            val rowH = s * 0.135f
            val gap = s * 0.025f
            val startY = s * 0.25f
            for (i in types.indices) {
                val top = startY + i * (rowH + gap)
                val halfW = s * if (i == 3) 0.30f else 0.37f
                rowRects[i].set(cx - halfW, top, cx + halfW, top + rowH)
                pFill.color = 0xFF1F242D.toInt()
                c.drawRoundRect(rowRects[i], rowH / 2f, rowH / 2f, pFill)

                val badgeCol = if (types[i] == SportType.KAYAK) 0xFF2563EB.toInt() else 0xFF16A34A.toInt()
                pFill.color = badgeCol
                c.drawCircle(rowRects[i].left + rowH * 0.52f, rowRects[i].centerY(), rowH * 0.30f, pFill)

                pText.color = 0xFFF8FAFC.toInt(); pText.textSize = s * 0.052f; pText.textAlign = Paint.Align.LEFT
                c.drawText(types[i].title, rowRects[i].left + rowH * 0.96f, rowRects[i].centerY() + s * 0.018f, pText)
            }
            pText.textAlign = Paint.Align.CENTER
            drawHDots(c, cx, s * 0.92f, 2, 0, s)
        }

        // --- 2. Список записей (История) ---
        private fun drawHistoryList(c: Canvas, cx: Float, cy: Float, s: Float) {
            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.048f
            c.drawText(timeFmt.format(Date()), cx, s * 0.12f, pSub)
            pText.color = Color.WHITE; pText.textSize = s * 0.058f
            c.drawText("Записи (${workouts.size})", cx, s * 0.20f, pText)

            if (workouts.isEmpty()) {
                pSub.color = 0xFF64748B.toInt(); pSub.textSize = s * 0.054f
                c.drawText("Пока нет записей", cx, cy, pSub)
            } else {
                val rowH = s * 0.21f
                for (slot in 0 until 2) {
                    val idx = historyScrollIdx + slot
                    if (idx >= workouts.size) { rowRects[slot].setEmpty(); continue }
                    val w = workouts[idx]
                    val top = s * (0.28f + slot * 0.28f)
                    rowRects[slot].set(cx - s * 0.38f, top, cx + s * 0.38f, top + rowH)
                    pFill.color = 0xFF1F242D.toInt()
                    c.drawRoundRect(rowRects[slot], rowH * 0.42f, rowH * 0.42f, pFill)

                    pText.textAlign = Paint.Align.LEFT
                    pSub.textAlign = Paint.Align.LEFT
                    pText.color = Color.WHITE; pText.textSize = s * 0.050f
                    c.drawText("${dateFmt.format(Date(w.startMs))} · ${w.sport.title}", rowRects[slot].left + s * 0.06f, top + rowH * 0.42f, pText)
                    pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.046f
                    c.drawText("${fmtDist(w.distM)} км · ${fmtDur(w.activeMs)}", rowRects[slot].left + s * 0.06f, top + rowH * 0.78f, pSub)

                    pFill.color = if (w.synced) 0xFF22C55E.toInt() else 0xFFF59E0B.toInt()
                    c.drawCircle(rowRects[slot].right - s * 0.06f, rowRects[slot].centerY(), s * 0.018f, pFill)
                }
                pText.textAlign = Paint.Align.CENTER
                pSub.textAlign = Paint.Align.CENTER
            }
            drawHDots(c, cx, s * 0.92f, 2, 1, s)
        }

        // --- 3. Экран старта GO (прогрев GPS, янтарный без GPS / зелёный с GPS) ---
        private fun drawStartGo(c: Canvas, cx: Float, cy: Float, s: Float) {
            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.048f
            c.drawText(timeFmt.format(Date()), cx, s * 0.13f, pSub)
            pText.color = Color.WHITE; pText.textSize = s * 0.058f
            c.drawText(TrackerState.sport.title, cx, s * 0.22f, pText)

            val goR = s * 0.155f
            goBtnRect.set(cx - goR, cy - goR - s * 0.02f, cx + goR, cy + goR - s * 0.02f)
            pFill.color = if (TrackerState.gpsLocked) 0xFF16A34A.toInt() else 0xFFD97706.toInt()
            c.drawCircle(goBtnRect.centerX(), goBtnRect.centerY(), goR, pFill)
            pText.color = Color.WHITE; pText.textSize = s * 0.092f
            c.drawText("GO", goBtnRect.centerX(), goBtnRect.centerY() + s * 0.032f, pText)

            // GPS слева
            val gx = cx - s * 0.29f
            val gy = cy - s * 0.02f
            pText.color = if (TrackerState.gpsLocked) 0xFF22C55E.toInt() else 0xFFD97706.toInt()
            pText.textSize = s * 0.046f
            c.drawText("GPS", gx, gy - s * 0.01f, pText)
            pSub.color = 0xFFCBD5E1.toInt(); pSub.textSize = s * 0.042f
            val gpsTxt = if (TrackerState.gpsLocked) "±${TrackerState.gpsAccuracyM.roundToInt()}м" else "поиск"
            c.drawText(gpsTxt, gx, gy + s * 0.055f, pSub)

            // Пульс справа
            val hx = cx + s * 0.29f
            drawHeart(c, hx, gy - s * 0.025f, s * 0.028f, 0xFFEF4444.toInt())
            pSub.color = Color.WHITE; pSub.textSize = s * 0.050f
            c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", hx, gy + s * 0.055f, pSub)

            // Шестерёнка настроек снизу
            val gr = s * 0.082f
            gearBtnRect.set(cx - gr, s * 0.72f, cx + gr, s * 0.72f + gr * 2f)
            pFill.color = 0xFF23272F.toInt()
            c.drawCircle(gearBtnRect.centerX(), gearBtnRect.centerY(), gr, pFill)
            pStroke.color = 0xFFE2E8F0.toInt(); pStroke.strokeWidth = s * 0.012f
            c.drawCircle(gearBtnRect.centerX(), gearBtnRect.centerY(), gr * 0.38f, pStroke)

            drawVDots(c, cx, cy, s * 0.43f, 0, s)
        }

        // --- 4. Настройки режима ---
        private fun drawSettings(c: Canvas, cx: Float, cy: Float, s: Float) {
            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.046f
            c.drawText("НАСТРОЙКИ", cx, s * 0.16f, pSub)

            val rowH = s * 0.145f
            val rows = listOf(
                "Трек: " + (TrackerState.preloadedRoute?.name?.take(12) ?: "выкл"),
                "Автопауза: " + if (TrackerState.autoPauseEnabled) "вкл" else "выкл",
                "Единицы: " + if (TrackerState.useKmh) "км/ч" else "мин/км"
            )
            for (i in rows.indices) {
                val top = s * (0.24f + i * 0.19f)
                rowRects[i].set(cx - s * 0.36f, top, cx + s * 0.36f, top + rowH)
                pFill.color = 0xFF1F242D.toInt()
                c.drawRoundRect(rowRects[i], rowH / 2f, rowH / 2f, pFill)
                pText.color = 0xFFF8FAFC.toInt(); pText.textSize = s * 0.048f
                c.drawText(rows[i], cx, rowRects[i].centerY() + s * 0.016f, pText)
            }
            drawVDots(c, cx, cy, s * 0.43f, 1, s)
        }

        // --- 5. Просмотр записи из Истории (2 страницы по скроллу) ---
        private fun drawHistoryDetail(c: Canvas, cx: Float, cy: Float, s: Float) {
            val w = selectedWorkout ?: return
            if (historySubPage == 0) {
                pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.044f
                c.drawText("${dateFmt.format(Date(w.startMs))} · ${w.sport.title}", cx, s * 0.15f, pSub)

                // Рисуем трек записи в центральной зоне
                val valid = selectedWorkoutPts.filter { !it.lat.isNaN() && !it.lon.isNaN() && (it.lat != 0.0 || it.lon != 0.0) }
                if (valid.size >= 2) {
                    var minLat = Double.MAX_VALUE; var maxLat = -Double.MAX_VALUE
                    var minLon = Double.MAX_VALUE; var maxLon = -Double.MAX_VALUE
                    for (p in valid) {
                        if (p.lat < minLat) minLat = p.lat; if (p.lat > maxLat) maxLat = p.lat
                        if (p.lon < minLon) minLon = p.lon; if (p.lon > maxLon) maxLon = p.lon
                    }
                    val midLat = (minLat + maxLat) / 2.0
                    val cosLat = cos(Math.toRadians(midLat)).coerceAtLeast(0.1)
                    val spanX = max((maxLon - minLon) * cosLat, 0.0002)
                    val spanY = max(maxLat - minLat, 0.0002)
                    val boxW = s * 0.56f; val boxH = s * 0.36f
                    val scale = min(boxW / spanX, boxH / spanY)
                    val midLon = (minLon + maxLon) / 2.0
                    val mapCy = s * 0.42f

                    pathTmp.reset()
                    valid.forEachIndexed { idx, p ->
                        val px = cx + ((p.lon - midLon) * cosLat * scale).toFloat()
                        val py = mapCy - ((p.lat - midLat) * scale).toFloat()
                        if (idx == 0) pathTmp.moveTo(px, py) else pathTmp.lineTo(px, py)
                    }
                    pStroke.color = 0xFFFF6B00.toInt(); pStroke.strokeWidth = s * 0.013f
                    c.drawPath(pathTmp, pStroke)
                } else {
                    pSub.color = 0xFF64748B.toInt(); pSub.textSize = s * 0.048f
                    c.drawText("Нет GPS-трека", cx, s * 0.42f, pSub)
                }

                pText.color = Color.WHITE; pText.textSize = s * 0.090f
                c.drawText("${fmtDist(w.distM)} км", cx, s * 0.74f, pText)
                pSub.color = 0xFFCBD5E1.toInt(); pSub.textSize = s * 0.056f
                c.drawText(fmtDur(w.activeMs), cx, s * 0.84f, pSub)
                drawVDots(c, cx, cy, s * 0.43f, 0, s)
            } else {
                // Вторая страница записи: метрики, зоны, кнопки
                val avgSpd = avgSpeedMs(w.distM, w.activeMs)
                pSub.color = 0xFFCBD5E1.toInt(); pSub.textSize = s * 0.046f
                c.drawText("${fmtPaceOrSpeed(avgSpd, w.sport.defaultKmh)} · ♥${w.avgHr} · +${w.ascentM.roundToInt()}м", cx, s * 0.18f, pSub)

                // Полоска зон ЧСС
                val totalZ = w.zoneSec.sum().coerceAtLeast(1)
                val barW = s * 0.62f
                var bx = cx - barW / 2f
                for (z in 0 until 5) {
                    val segW = barW * (w.zoneSec[z].toFloat() / totalZ.toFloat())
                    if (segW > 2f) {
                        pFill.color = HrZones.colorOf(z + 1)
                        c.drawRect(bx, s * 0.23f, bx + segW - 2f, s * 0.265f, pFill)
                    }
                    bx += segW
                }

                val btnH = s * 0.125f
                rowRects[0].set(cx - s * 0.34f, s * 0.32f, cx + s * 0.34f, s * 0.32f + btnH)
                pFill.color = 0xFF1F242D.toInt()
                c.drawRoundRect(rowRects[0], btnH / 2f, btnH / 2f, pFill)
                pText.color = 0xFF7DD3FC.toInt(); pText.textSize = s * 0.048f
                c.drawText("На карту как фон", cx, rowRects[0].centerY() + s * 0.016f, pText)

                // Две кнопки рядом: .fit (основная) и .gpx
                rowRects[1].set(cx - s * 0.34f, s * 0.48f, cx - s * 0.02f, s * 0.48f + btnH)
                pFill.color = 0xFF16A34A.toInt()
                c.drawRoundRect(rowRects[1], btnH / 2f, btnH / 2f, pFill)
                pText.color = Color.WHITE; pText.textSize = s * 0.050f
                c.drawText(if (w.synced) ".fit ✓" else "В .fit", rowRects[1].centerX(), rowRects[1].centerY() + s * 0.016f, pText)

                rowRects[2].set(cx + s * 0.02f, s * 0.48f, cx + s * 0.34f, s * 0.48f + btnH)
                pFill.color = 0xFF2563EB.toInt()
                c.drawRoundRect(rowRects[2], btnH / 2f, btnH / 2f, pFill)
                c.drawText("В .gpx", rowRects[2].centerX(), rowRects[2].centerY() + s * 0.016f, pText)

                rowRects[3].set(cx - s * 0.24f, s * 0.67f, cx + s * 0.24f, s * 0.80f)
                pText.color = 0xFFEF4444.toInt(); pText.textSize = s * 0.048f
                val delLabel = if (System.currentTimeMillis() < deleteConfirmUntilMs) "Точно удалить?" else "Удалить"
                c.drawText(delLabel, cx, rowRects[3].centerY() + s * 0.015f, pText)

                drawVDots(c, cx, cy, s * 0.43f, 1, s)
            }
        }

        // --- 6. Запись: Экран 0 — Пауза / Стоп / Плеер ---
        private fun drawPauseScreen(c: Canvas, cx: Float, cy: Float, s: Float) {
            val paused = TrackerState.isPaused || TrackerState.isAutoPaused
            if (paused) {
                pStroke.color = 0xFFD97706.toInt(); pStroke.strokeWidth = s * 0.018f
                c.drawCircle(cx, cy, s * 0.485f, pStroke)
            }

            pText.color = if (paused) 0xFFF59E0B.toInt() else Color.WHITE
            pText.textSize = s * 0.058f
            c.drawText(if (paused) "ПАУЗА" else TrackerState.sport.title, cx, s * 0.22f, pText)

            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.048f
            c.drawText("${fmtDur(TrackerState.activeMs)} · ${fmtDist(TrackerState.distM)} км", cx, s * 0.30f, pSub)

            val btnH = s * 0.20f
            stopBtnRect.set(cx - s * 0.38f, cy - btnH * 0.55f, cx - s * 0.04f, cy + btnH * 0.45f)
            pFill.color = 0xFFE11D48.toInt()
            c.drawRoundRect(stopBtnRect, btnH / 2f, btnH / 2f, pFill)
            pStroke.color = Color.WHITE; pStroke.strokeWidth = s * 0.016f
            val sx = stopBtnRect.centerX(); val sy = stopBtnRect.centerY(); val d = s * 0.032f
            c.drawLine(sx - d, sy - d, sx + d, sy + d, pStroke)
            c.drawLine(sx + d, sy - d, sx - d, sy + d, pStroke)

            pauseBtnRect.set(cx + s * 0.04f, cy - btnH * 0.55f, cx + s * 0.38f, cy + btnH * 0.45f)
            pFill.color = 0xFF16A34A.toInt()
            c.drawRoundRect(pauseBtnRect, btnH / 2f, btnH / 2f, pFill)
            val px = pauseBtnRect.centerX(); val py = pauseBtnRect.centerY()
            pFill.color = Color.WHITE
            if (paused) {
                pathTmp.reset()
                pathTmp.moveTo(px - d * 0.7f, py - d)
                pathTmp.lineTo(px + d * 1.1f, py)
                pathTmp.lineTo(px - d * 0.7f, py + d)
                pathTmp.close()
                c.drawPath(pathTmp, pFill)
            } else {
                c.drawRect(px - d * 0.85f, py - d, px - d * 0.25f, py + d, pFill)
                c.drawRect(px + d * 0.25f, py - d, px + d * 0.85f, py + d, pFill)
            }

            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.038f
            c.drawText("Удерж. Стоп", sx, stopBtnRect.bottom + s * 0.055f, pSub)
            c.drawText(if (paused) "Продолжить" else "Пауза", px, pauseBtnRect.bottom + s * 0.055f, pSub)

            // Кнопка системного плеера
            playerBtnRect.set(cx - s * 0.20f, s * 0.72f, cx + s * 0.20f, s * 0.83f)
            pFill.color = 0xFF1F242D.toInt()
            c.drawRoundRect(playerBtnRect, s * 0.055f, s * 0.055f, pFill)
            pSub.color = 0xFFCBD5E1.toInt(); pSub.textSize = s * 0.045f
            c.drawText("Плеер", cx, playerBtnRect.centerY() + s * 0.015f, pSub)

            drawHDots(c, cx, s * 0.92f, 3, 0, s)
        }

        // --- 7. Запись: Экран 1 — Главный (Стиль B + 1-в-1 AOD) ---
        private fun drawMainDigits(c: Canvas, cx: Float, cy: Float, s: Float) {
            val paused = TrackerState.isPaused || TrackerState.isAutoPaused
            val zone = HrZones.zoneOf(TrackerState.curHr)
            val mainCol = if (isAmbient) 0xFF9CA3AF.toInt() else 0xFFF8FAFC.toInt()
            val subCol = if (isAmbient) 0xFF4B5563.toInt() else 0xFF64748B.toInt()

            // Дуга зон ЧСС (5 сегментов)
            val arcR = s * 0.45f
            arcRect.set(cx - arcR, cy - arcR, cx + arcR, cy + arcR)
            val starts = floatArrayOf(140f, 193.5f, 247f, 300.5f, 354f)
            for (z in 1..5) {
                val active = (z == zone)
                if (isAmbient && !active) continue
                pStroke.color = if (isAmbient) 0xFF1F5C3A.toInt() else HrZones.colorOf(z)
                pStroke.alpha = if (active) 255 else 75
                pStroke.strokeWidth = if (active) s * (if (isAmbient) 0.014f else 0.026f) else s * 0.013f
                c.drawArc(arcRect, starts[z - 1], 46f, false, pStroke)
            }
            pStroke.alpha = 255

            if (paused && !isAmbient) {
                pStroke.color = 0xFFD97706.toInt(); pStroke.strokeWidth = s * 0.014f
                c.drawCircle(cx, cy, s * 0.488f, pStroke)
            }

            // Дистанция (верх)
            pText.color = mainCol; pText.textSize = s * 0.145f
            c.drawText(fmtDist(TrackerState.distM), cx - s * 0.03f, s * 0.30f, pText)
            pSub.color = subCol; pSub.textSize = s * 0.048f
            c.drawText("км", cx + s * 0.18f, s * 0.30f, pSub)

            if (!isAmbient) {
                pStroke.color = 0xFF1E242E.toInt(); pStroke.strokeWidth = 2f
                c.drawLine(cx - s * 0.28f, s * 0.36f, cx + s * 0.28f, s * 0.36f, pStroke)
            }

            // Время (лево) и Пульс (право)
            pText.color = mainCol; pText.textSize = s * 0.090f
            c.drawText(fmtDur(TrackerState.activeMs), cx - s * 0.18f, s * 0.50f, pText)
            pSub.color = subCol; pSub.textSize = s * 0.036f
            c.drawText(if (paused) "ПАУЗА" else "ВРЕМЯ", cx - s * 0.18f, s * 0.56f, pSub)

            val hrCol = if (isAmbient) mainCol else (if (zone > 0) HrZones.colorOf(zone) else mainCol)
            pText.color = hrCol; pText.textSize = s * 0.098f
            c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", cx + s * 0.14f, s * 0.50f, pText)
            drawHeart(c, cx + s * 0.27f, s * 0.475f, s * 0.024f, if (isAmbient) subCol else hrCol)
            pSub.color = subCol; pSub.textSize = s * 0.036f
            c.drawText(if (zone > 0) "ПУЛЬС Z$zone" else "ПУЛЬС", cx + s * 0.18f, s * 0.56f, pSub)

            // Темп / Скорость (низ — контрастный оранжевый в стиле B)
            val paceStr = fmtPaceOrSpeed(TrackerState.curSpeedMs, TrackerState.useKmh)
            pText.color = if (isAmbient) mainCol else 0xFFFF8C1A.toInt()
            pText.textSize = s * 0.135f
            c.drawText(paceStr, cx - s * 0.03f, s * 0.74f, pText)
            pSub.color = subCol; pSub.textSize = s * 0.045f
            c.drawText(if (TrackerState.useKmh) "км/ч" else "/км", cx + s * 0.17f, s * 0.74f, pSub)

            val avgStr = fmtPaceOrSpeed(avgSpeedMs(TrackerState.distM, TrackerState.activeMs), TrackerState.useKmh)
            pSub.color = subCol; pSub.textSize = s * 0.038f
            c.drawText("ср. $avgStr", cx, s * 0.805f, pSub)

            // Время суток и батарея
            pSub.color = subCol; pSub.textSize = s * 0.042f
            c.drawText("${timeFmt.format(Date())} · ${getBatteryPct()}%", cx, s * 0.875f, pSub)

            drawHDots(c, cx, s * 0.935f, 3, 1, s)
            drawVDots(c, cx, cy, s * 0.39f, 0, s)
        }

        // --- 8. Запись: Экран 1.2 — Доп. метрики ---
        private fun drawExtraMetrics(c: Canvas, cx: Float, cy: Float, s: Float) {
            val avgStr = fmtPaceOrSpeed(avgSpeedMs(TrackerState.distM, TrackerState.activeMs), TrackerState.useKmh)
            pSub.color = 0xFF64748B.toInt(); pSub.textSize = s * 0.040f
            c.drawText(if (TrackerState.useKmh) "СРЕДНЯЯ СКОРОСТЬ" else "СРЕДНИЙ ТЕМП", cx, s * 0.18f, pSub)
            pText.color = Color.WHITE; pText.textSize = s * 0.105f
            c.drawText(avgStr, cx, s * 0.30f, pText)

            pStroke.color = 0xFF1F242D.toInt(); pStroke.strokeWidth = 2f
            c.drawLine(cx - s * 0.32f, s * 0.35f, cx + s * 0.32f, s * 0.35f, pStroke)
            c.drawLine(cx, s * 0.35f, cx, s * 0.75f, pStroke)
            c.drawLine(cx - s * 0.32f, s * 0.56f, cx + s * 0.32f, s * 0.56f, pStroke)

            pText.color = 0xFF22C55E.toInt(); pText.textSize = s * 0.075f
            c.drawText("+${TrackerState.ascentM.roundToInt()}м", cx - s * 0.17f, s * 0.47f, pText)
            pSub.color = 0xFF64748B.toInt(); pSub.textSize = s * 0.036f
            c.drawText("ПОДЪЁМ", cx - s * 0.17f, s * 0.53f, pSub)

            pText.color = 0xFF38BDF8.toInt(); pText.textSize = s * 0.075f
            c.drawText("-${TrackerState.descentM.roundToInt()}м", cx + s * 0.17f, s * 0.47f, pText)
            c.drawText("СПУСК", cx + s * 0.17f, s * 0.53f, pSub)

            pText.color = 0xFFE5E7EB.toInt(); pText.textSize = s * 0.075f
            val altStr = if (TrackerState.curAltM.isNaN()) "--" else "${TrackerState.curAltM.roundToInt()}м"
            c.drawText(altStr, cx - s * 0.17f, s * 0.67f, pText)
            c.drawText("ВЫСОТА", cx - s * 0.17f, s * 0.73f, pSub)

            c.drawText(if (TrackerState.curCad > 0) "${TrackerState.curCad}" else "--", cx + s * 0.17f, s * 0.67f, pText)
            c.drawText("КАДЕНС", cx + s * 0.17f, s * 0.73f, pSub)

            pSub.color = 0xFF94A3B8.toInt(); pSub.textSize = s * 0.044f
            c.drawText("GPS ±${if (TrackerState.gpsLocked) TrackerState.gpsAccuracyM.roundToInt() else 99}м", cx, s * 0.85f, pSub)

            drawVDots(c, cx, cy, s * 0.43f, 1, s)
        }

        // --- 9. Запись: Экран 2 — Карта + инфа (Коронка = зум, 1-в-1 AOD) ---
        private fun drawMapScreen(c: Canvas, cx: Float, cy: Float, s: Float) {
            val route = TrackerState.preloadedRoute
            val ptsCopy = synchronized(TrackerState.points) { TrackerState.points.toList() }

            // Опорная точка: текущая позиция или старт предзагруженного трека
            val refLat: Double
            val refLon: Double
            val hasPos = !TrackerState.curLat.isNaN() && !TrackerState.curLon.isNaN()
            if (hasPos) {
                refLat = TrackerState.curLat
                refLon = TrackerState.curLon
            } else if (route != null && route.points.isNotEmpty()) {
                refLat = route.points[0].lat
                refLon = route.points[0].lon
            } else {
                refLat = Double.NaN
                refLon = Double.NaN
            }

            val scaleMeters = zoomStepsM[zoomIdx]
            val metersPerPx = (scaleMeters * 2.0) / (s * 0.82)

            if (!refLat.isNaN()) {
                val mPerLat = 111320.0
                val mPerLon = 111320.0 * cos(Math.toRadians(refLat)).coerceAtLeast(0.1)

                // 1) Предзагруженная тренировка: тонкая сплошная линия
                if (route != null && route.points.size >= 2) {
                    pathTmp.reset()
                    route.points.forEachIndexed { i, p ->
                        val px = cx + ((p.lon - refLon) * mPerLon / metersPerPx).toFloat()
                        val py = cy - ((p.lat - refLat) * mPerLat / metersPerPx).toFloat()
                        if (i == 0) pathTmp.moveTo(px, py) else pathTmp.lineTo(px, py)
                    }
                    pStroke.color = if (isAmbient) 0xFF525860.toInt() else 0xFF38BDF8.toInt()
                    pStroke.strokeWidth = s * 0.007f
                    c.drawPath(pathTmp, pStroke)
                }

                // 2) Текущая запись: равномерно яркая и толще
                var started = false
                pathTmp.reset()
                for (p in ptsCopy) {
                    if (p.lat.isNaN() || p.lon.isNaN() || (p.lat == 0.0 && p.lon == 0.0)) continue
                    val px = cx + ((p.lon - refLon) * mPerLon / metersPerPx).toFloat()
                    val py = cy - ((p.lat - refLat) * mPerLat / metersPerPx).toFloat()
                    if (!started) { pathTmp.moveTo(px, py); started = true } else pathTmp.lineTo(px, py)
                }
                if (started) {
                    pStroke.color = if (isAmbient) 0xFFD1D5DB.toInt() else 0xFFFF6B00.toInt()
                    pStroke.strokeWidth = s * 0.015f
                    c.drawPath(pathTmp, pStroke)
                }

                // Стрелка текущей позиции по центру
                if (hasPos) {
                    c.save()
                    c.rotate(TrackerState.curBearing, cx, cy)
                    val a = s * 0.028f
                    pathTmp.reset()
                    pathTmp.moveTo(cx, cy - a * 1.2f)
                    pathTmp.lineTo(cx + a * 0.9f, cy + a)
                    pathTmp.lineTo(cx, cy + a * 0.45f)
                    pathTmp.lineTo(cx - a * 0.9f, cy + a)
                    pathTmp.close()
                    pFill.color = if (isAmbient) 0xFFD1D5DB.toInt() else Color.WHITE
                    c.drawPath(pathTmp, pFill)
                    c.restore()
                }
            } else {
                pSub.color = 0xFF64748B.toInt(); pSub.textSize = s * 0.048f
                c.drawText("Поиск GPS...", cx, cy, pSub)
            }

            // Масштаб у левого края
            val barPx = (scaleMeters * 0.5 / metersPerPx).toFloat().coerceIn(s * 0.08f, s * 0.16f)
            val bx = s * 0.08f
            pStroke.color = if (isAmbient) 0xFF4B5563.toInt() else 0xFF64748B.toInt()
            pStroke.strokeWidth = 2f
            c.drawLine(bx, cy, bx + barPx, cy, pStroke)
            c.drawLine(bx, cy - 5f, bx, cy, pStroke)
            c.drawLine(bx + barPx, cy - 5f, bx + barPx, cy, pStroke)
            pSub.color = pStroke.color; pSub.textSize = s * 0.034f
            val scLabel = if (scaleMeters >= 1000f) "${(scaleMeters / 1000f).roundToInt()} км" else "${scaleMeters.roundToInt()} м"
            c.drawText(scLabel, bx + barPx / 2f, cy + s * 0.045f, pSub)

            // Плавное затемнение сверху и снизу под цифры
            pFill.shader = LinearGradient(0f, 0f, 0f, s * 0.28f, 0xF0000000.toInt(), 0x00000000, Shader.TileMode.CLAMP)
            c.drawRect(0f, 0f, width.toFloat(), s * 0.28f, pFill)
            pFill.shader = LinearGradient(0f, s * 0.72f, 0f, s, 0x00000000, 0xF0000000.toInt(), Shader.TileMode.CLAMP)
            c.drawRect(0f, s * 0.72f, width.toFloat(), height.toFloat(), pFill)
            pFill.shader = null

            // Верхняя дужка зоны ЧСС
            val zone = HrZones.zoneOf(TrackerState.curHr)
            if (zone > 0) {
                val rArc = s * 0.47f
                arcRect.set(cx - rArc, cy - rArc, cx + rArc, cy + rArc)
                pStroke.color = if (isAmbient) 0xFF1F5C3A.toInt() else HrZones.colorOf(zone)
                pStroke.strokeWidth = s * 0.014f
                c.drawArc(arcRect, 250f, 40f, false, pStroke)
            }

            val mainCol = if (isAmbient) 0xFF9CA3AF.toInt() else 0xFFF8FAFC.toInt()
            val subCol = if (isAmbient) 0xFF6B7280.toInt() else 0xFF94A3B8.toInt()

            // Верхние цифры: время + темп
            pSub.color = subCol; pSub.textSize = s * 0.044f
            c.drawText(fmtDur(TrackerState.activeMs), cx, s * 0.145f, pSub)
            pText.color = mainCol; pText.textSize = s * 0.080f
            val u = if (TrackerState.useKmh) " км/ч" else " /км"
            c.drawText(fmtPaceOrSpeed(TrackerState.curSpeedMs, TrackerState.useKmh) + u, cx, s * 0.235f, pText)

            // Нижние цифры: дистанция (или прогресс по треку) + пульс
            pText.color = mainCol; pText.textSize = s * 0.058f
            val distTxt = if (route != null && route.totalDistM > 100.0) {
                String.format(Locale.US, "%.1f/%.1f", TrackerState.distM / 1000.0, route.totalDistM / 1000.0)
            } else {
                "${fmtDist(TrackerState.distM)} км"
            }
            c.drawText(distTxt, cx - s * 0.14f, s * 0.83f, pText)

            val hrCol = if (isAmbient) mainCol else (if (zone > 0) HrZones.colorOf(zone) else mainCol)
            pText.color = hrCol; pText.textSize = s * 0.062f
            c.drawText(if (TrackerState.curHr > 0) "${TrackerState.curHr}" else "--", cx + s * 0.13f, s * 0.83f, pText)
            drawHeart(c, cx + s * 0.23f, s * 0.81f, s * 0.020f, if (isAmbient) subCol else hrCol)

            drawHDots(c, cx, s * 0.93f, 3, 2, s)
        }
    }
}
""")
