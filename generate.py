import os
import zlib
import struct
import math
import shutil

# 1. Корневой build.gradle.kts
with open("build.gradle.kts", "w", encoding="utf-8") as f:
    f.write("""plugins {
    id("com.android.application") version "8.4.1" apply false
    id("org.jetbrains.kotlin.android") version "1.9.23" apply false
}
""")

# 2. settings.gradle.kts
with open("settings.gradle.kts", "w", encoding="utf-8") as f:
    f.write("""pluginManagement {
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
rootProject.name = "WatchRec"
include(":app")
""")

# 3. gradle.properties
with open("gradle.properties", "w", encoding="utf-8") as f:
    f.write("""org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
""")

# 4. app/build.gradle.kts
os.makedirs("app", exist_ok=True)
with open("app/build.gradle.kts", "w", encoding="utf-8") as f:
    f.write("""plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.watchrec.voicerecorder"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.watchrec.voicerecorder"
        minSdk = 30
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }

    signingConfigs {
        create("release") {
            storeFile = rootProject.file("release.keystore")
            storePassword = "123456"
            keyAlias = "watchkey"
            keyPassword = "123456"
            enableV1Signing = true
            enableV2Signing = true
            enableV3Signing = false
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("androidx.core:core-ktx:1.13.1")
}
""")

# 5. Очистка и создание структуры папок
if os.path.exists("app/src/main/java"):
    shutil.rmtree("app/src/main/java")
if os.path.exists("app/src/main/res"):
    shutil.rmtree("app/src/main/res")

os.makedirs("app/src/main/res/drawable-nodpi", exist_ok=True)
os.makedirs("app/src/main/res/values", exist_ok=True)
os.makedirs("app/src/main/java/com/watchrec/voicerecorder", exist_ok=True)

# 6. Генерация PNG-иконок средствами стандартной библиотеки Python (zlib + struct)
def write_png_rgba(filename, w, h, pixel_func):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            r, g, b, a = pixel_func(x, y, w, h)
            raw.extend((r, g, b, a))

    def chunk(t, d):
        return struct.pack("!I", len(d)) + t + d + struct.pack("!I", zlib.crc32(t + d) & 0xffffffff)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(filename, "wb") as f:
        f.write(png)

def app_icon_pixel(x, y, w, h):
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    d = math.hypot(x - cx, y - cy)
    if d <= 52.0:
        return (255, 42, 42, 255)
    if 74.0 <= d <= 82.0:
        return (255, 255, 255, 255)
    if d <= 94.0:
        return (0, 0, 0, 255)
    return (0, 0, 0, 0)

write_png_rgba("app/src/main/res/drawable-nodpi/ic_launcher.png", 192, 192, app_icon_pixel)

def notif_icon_pixel(x, y, w, h):
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    d = math.hypot(x - cx, y - cy)
    if d <= 12.0 or (17.0 <= d <= 20.0):
        return (255, 255, 255, 255)
    return (0, 0, 0, 0)

write_png_rgba("app/src/main/res/drawable-nodpi/ic_notif.png", 48, 48, notif_icon_pixel)

# 7. res/values/strings.xml
with open("app/src/main/res/values/strings.xml", "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">WatchRec</string>
</resources>
""")

# 8. AndroidManifest.xml
with open("app/src/main/AndroidManifest.xml", "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-feature android:name="android.hardware.type.watch" />
    <uses-feature android:name="android.hardware.microphone" android:required="true" />

    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="32" />
    <uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE" />

    <application
        android:allowBackup="false"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name"
        android:requestLegacyExternalStorage="true">

        <uses-library
            android:name="com.google.android.wearable"
            android:required="false" />

        <meta-data
            android:name="com.google.android.wearable.standalone"
            android:value="true" />

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTask"
            android:excludeFromRecents="true"
            android:label="@string/app_name"
            android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".RecorderService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="microphone" />

    </application>
</manifest>
""")

# 9. Haptics.kt
with open("app/src/main/java/com/watchrec/voicerecorder/Haptics.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import android.content.Context
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager

object Haptics {
    private fun getVibrator(context: Context): Vibrator? {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val vm = context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager
            vm?.defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
        }
    }

    fun vibrateStart(context: Context) {
        val v = getVibrator(context) ?: return
        if (!v.hasVibrator()) return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            v.vibrate(VibrationEffect.createOneShot(35L, 90))
        } else {
            @Suppress("DEPRECATION")
            v.vibrate(35L)
        }
    }

    fun vibrateStop(context: Context) {
        val v = getVibrator(context) ?: return
        if (!v.hasVibrator()) return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val timings = longArrayOf(0L, 45L, 70L, 45L)
            val amplitudes = intArrayOf(0, 180, 0, 180)
            v.vibrate(VibrationEffect.createWaveform(timings, amplitudes, -1))
        } else {
            @Suppress("DEPRECATION")
            v.vibrate(longArrayOf(0L, 45L, 70L, 45L), -1)
        }
    }
}
""")

# 10. StorageHelper.kt
with open("app/src/main/java/com/watchrec/voicerecorder/StorageHelper.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import android.media.MediaMetadataRetriever
import android.os.Environment
import java.io.File
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

data class RecordingItem(
    val file: File,
    val createdAtMs: Long,
    val durationSec: Int
)

object StorageHelper {
    fun getRecordingsDir(): File {
        val base = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_RECORDINGS)
        val dir = File(base, "WatchRec")
        if (!dir.exists()) {
            dir.mkdirs()
        }
        return dir
    }

    fun createNewOutputFile(): File {
        val dir = getRecordingsDir()
        val sdf = SimpleDateFormat("yyyy-MM-dd_HH-mm-ss", Locale.US)
        val name = "rec_${sdf.format(Date())}.m4a"
        return File(dir, name)
    }

    fun listRecordings(excludeFile: File? = null): List<RecordingItem> {
        val dir = getRecordingsDir()
        val files = dir.listFiles { f ->
            f.isFile && f.name.endsWith(".m4a", ignoreCase = true) && f.length() > 0L &&
                (excludeFile == null || f.absolutePath != excludeFile.absolutePath)
        } ?: return emptyList()

        val nameFormat = SimpleDateFormat("yyyy-MM-dd_HH-mm-ss", Locale.US)

        return files.map { file ->
            val ts = parseTimestampFromName(file.name, nameFormat) ?: file.lastModified()
            val durSec = readDurationSeconds(file)
            RecordingItem(file = file, createdAtMs = ts, durationSec = durSec)
        }.sortedByDescending { it.createdAtMs }
    }

    private fun parseTimestampFromName(name: String, sdf: SimpleDateFormat): Long? {
        if (!name.startsWith("rec_") || !name.endsWith(".m4a")) return null
        val core = name.removePrefix("rec_").removeSuffix(".m4a")
        return try {
            sdf.parse(core)?.time
        } catch (_: Exception) {
            null
        }
    }

    private fun readDurationSeconds(file: File): Int {
        val retriever = MediaMetadataRetriever()
        return try {
            retriever.setDataSource(file.absolutePath)
            val durStr = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)
            val ms = durStr?.toLongOrNull() ?: 0L
            ((ms + 500L) / 1000L).toInt().coerceAtLeast(1)
        } catch (_: Exception) {
            1
        } finally {
            try {
                retriever.release()
            } catch (_: Exception) {
            }
        }
    }

    fun formatListLabel(item: RecordingItem): String {
        val ruLocale = Locale("ru", "RU")
        val dow = SimpleDateFormat("EE", ruLocale).format(Date(item.createdAtMs)).lowercase(ruLocale).trimEnd('.')
        val day = SimpleDateFormat("d", ruLocale).format(Date(item.createdAtMs))
        val month = formatShortMonthRu(item.createdAtMs)
        val time = SimpleDateFormat("HH:mm", Locale.US).format(Date(item.createdAtMs))
        return "$dow, $day $month $time  ${item.durationSec}s"
    }

    fun formatDetailDate(item: RecordingItem): String {
        val ruLocale = Locale("ru", "RU")
        val dow = SimpleDateFormat("EE", ruLocale).format(Date(item.createdAtMs)).lowercase(ruLocale).trimEnd('.')
        val day = SimpleDateFormat("d", ruLocale).format(Date(item.createdAtMs))
        val month = formatShortMonthRu(item.createdAtMs)
        val time = SimpleDateFormat("HH:mm", Locale.US).format(Date(item.createdAtMs))
        return "$dow, $day $month $time"
    }

    private fun formatShortMonthRu(ms: Long): String {
        val cal = Calendar.getInstance().apply { timeInMillis = ms }
        return when (cal.get(Calendar.MONTH)) {
            0 -> "янв."
            1 -> "февр."
            2 -> "мар."
            3 -> "апр."
            4 -> "мая"
            5 -> "июн."
            6 -> "июл."
            7 -> "авг."
            8 -> "сент."
            9 -> "окт."
            10 -> "нояб."
            else -> "дек."
        }
    }
}
""")

# 11. RecorderService.kt
with open("app/src/main/java/com/watchrec/voicerecorder/RecorderService.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.MediaRecorder
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import java.io.File

class RecorderService : Service() {

    companion object {
        const val ACTION_START = "com.watchrec.voicerecorder.ACTION_START"
        const val ACTION_STOP = "com.watchrec.voicerecorder.ACTION_STOP"
        const val CHANNEL_ID = "watchrec_mic_channel"
        const val NOTIF_ID = 1001

        @Volatile
        var isRecording: Boolean = false
            private set

        @Volatile
        var recordingStartMs: Long = 0L
            private set

        @Volatile
        var currentFile: File? = null
            private set

        private val listeners = mutableSetOf<(Boolean) -> Unit>()

        fun addStateListener(listener: (Boolean) -> Unit) {
            synchronized(listeners) {
                listeners.add(listener)
            }
        }

        fun removeStateListener(listener: (Boolean) -> Unit) {
            synchronized(listeners) {
                listeners.remove(listener)
            }
        }

        private fun notifyStateChanged(recording: Boolean) {
            val copy = synchronized(listeners) { listeners.toList() }
            copy.forEach { it(recording) }
        }
    }

    private var mediaRecorder: MediaRecorder? = null
    private var wakeLock: PowerManager.WakeLock? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> startRecordingInternal()
            ACTION_STOP -> stopRecordingInternal(vibrate = true)
        }
        return START_STICKY
    }

    private fun startRecordingInternal() {
        if (isRecording) return

        val notification = buildNotification()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIF_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } else {
            startForeground(NOTIF_ID, notification)
        }

        try {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "WatchRec::MicWakeLock").apply {
                setReferenceCounted(false)
                acquire(12 * 60 * 60 * 1000L)
            }

            val outFile = StorageHelper.createNewOutputFile()
            currentFile = outFile

            val recorder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                MediaRecorder(this)
            } else {
                @Suppress("DEPRECATION")
                MediaRecorder()
            }

            recorder.apply {
                setAudioSource(MediaRecorder.AudioSource.MIC)
                setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                setAudioSamplingRate(44100)
                setAudioEncodingBitRate(128000)
                setAudioChannels(1)
                setOutputFile(outFile.absolutePath)
                prepare()
                start()
            }

            mediaRecorder = recorder
            recordingStartMs = System.currentTimeMillis()
            isRecording = true
            notifyStateChanged(true)
        } catch (_: Exception) {
            cleanupHardware()
            isRecording = false
            currentFile = null
            notifyStateChanged(false)
            stopSelf()
        }
    }

    private fun stopRecordingInternal(vibrate: Boolean) {
        if (!isRecording) {
            stopSelf()
            return
        }
        cleanupHardware()
        isRecording = false
        recordingStartMs = 0L
        currentFile = null
        if (vibrate) {
            Haptics.vibrateStop(this)
        }
        notifyStateChanged(false)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } else {
            @Suppress("DEPRECATION")
            stopForeground(true)
        }
        stopSelf()
    }

    private fun cleanupHardware() {
        try {
            mediaRecorder?.stop()
        } catch (_: Exception) {
        }
        try {
            mediaRecorder?.reset()
            mediaRecorder?.release()
        } catch (_: Exception) {
        }
        mediaRecorder = null

        try {
            if (wakeLock?.isHeld == true) {
                wakeLock?.release()
            }
        } catch (_: Exception) {
        }
        wakeLock = null
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Запись звука",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                setSound(null, null)
                enableVibration(false)
                setShowBadge(false)
            }
            nm.createNotificationChannel(channel)
        }
    }

    private fun buildNotification(): Notification {
        val openIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(MainActivity.EXTRA_FROM_NOTIFICATION, true)
        }
        val piFlags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        val pendingOpen = PendingIntent.getActivity(this, 1, openIntent, piFlags)

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notif)
            .setContentTitle("WatchRec")
            .setContentText("Идёт запись")
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setContentIntent(pendingOpen)
            .build()
    }

    override fun onDestroy() {
        cleanupHardware()
        isRecording = false
        super.onDestroy()
    }
}
""")

# 12. LocalHttpServer.kt
with open("app/src/main/java/com/watchrec/voicerecorder/LocalHttpServer.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import java.io.BufferedInputStream
import java.io.BufferedOutputStream
import java.io.BufferedReader
import java.io.File
import java.io.FileInputStream
import java.io.InputStreamReader
import java.net.Inet4Address
import java.net.NetworkInterface
import java.net.ServerSocket
import java.net.Socket
import java.net.URLDecoder
import java.net.URLEncoder
import java.nio.charset.StandardCharsets

class LocalHttpServer(private val port: Int = 8080) {

    @Volatile
    var isRunning: Boolean = false
        private set

    private var serverSocket: ServerSocket? = null
    private var acceptThread: Thread? = null

    fun start(): Boolean {
        if (isRunning) return true
        return try {
            val socket = ServerSocket(port)
            socket.reuseAddress = true
            serverSocket = socket
            isRunning = true
            acceptThread = Thread {
                while (isRunning) {
                    try {
                        val client = socket.accept()
                        Thread { handleClient(client) }.start()
                    } catch (_: Exception) {
                        if (!isRunning) break
                    }
                }
            }.apply {
                isDaemon = true
                start()
            }
            true
        } catch (_: Exception) {
            isRunning = false
            false
        }
    }

    fun stop() {
        isRunning = false
        try {
            serverSocket?.close()
        } catch (_: Exception) {
        }
        serverSocket = null
    }

    fun getDeviceIpAddress(): String? {
        return try {
            val interfaces = NetworkInterface.getNetworkInterfaces() ?: return null
            for (intf in interfaces) {
                if (!intf.isUp || intf.isLoopback) continue
                val addrs = intf.inetAddresses
                for (addr in addrs) {
                    if (!addr.isLoopbackAddress && addr is Inet4Address) {
                        val ip = addr.hostAddress
                        if (!ip.isNullOrBlank()) return ip
                    }
                }
            }
            null
        } catch (_: Exception) {
            null
        }
    }

    private fun handleClient(client: Socket) {
        client.use { sock ->
            try {
                sock.soTimeout = 10000
                val reader = BufferedReader(InputStreamReader(sock.getInputStream(), StandardCharsets.UTF_8))
                val requestLine = reader.readLine() ?: return
                while (true) {
                    val line = reader.readLine() ?: break
                    if (line.isEmpty()) break
                }

                val parts = requestLine.split(" ")
                if (parts.size < 2 || parts[0] != "GET") {
                    sendTextResponse(sock, "405 Method Not Allowed", "text/plain; charset=utf-8", "Method Not Allowed")
                    return
                }

                val rawPath = parts[1].substringBefore("?")
                val out = BufferedOutputStream(sock.getOutputStream())

                if (rawPath == "/" || rawPath.isEmpty()) {
                    val html = buildHtmlPage()
                    val bodyBytes = html.toByteArray(StandardCharsets.UTF_8)
                    val header = (
                        "HTTP/1.1 200 OK\\r\\n" +
                        "Content-Type: text/html; charset=utf-8\\r\\n" +
                        "Content-Length: ${bodyBytes.size}\\r\\n" +
                        "Connection: close\\r\\n\\r\\n"
                    ).toByteArray(StandardCharsets.UTF_8)
                    out.write(header)
                    out.write(bodyBytes)
                    out.flush()
                } else if (rawPath.startsWith("/download/")) {
                    val encodedName = rawPath.removePrefix("/download/")
                    val fileName = URLDecoder.decode(encodedName, "UTF-8")
                    val safeName = File(fileName).name
                    val targetFile = File(StorageHelper.getRecordingsDir(), safeName)
                    if (!targetFile.exists() || !targetFile.isFile || !safeName.endsWith(".m4a", ignoreCase = true)) {
                        sendTextResponse(sock, "404 Not Found", "text/plain; charset=utf-8", "File not found")
                        return
                    }

                    val length = targetFile.length()
                    val header = (
                        "HTTP/1.1 200 OK\\r\\n" +
                        "Content-Type: audio/mp4\\r\\n" +
                        "Content-Disposition: attachment; filename=\\"$safeName\\"\\r\\n" +
                        "Content-Length: $length\\r\\n" +
                        "Connection: close\\r\\n\\r\\n"
                    ).toByteArray(StandardCharsets.UTF_8)
                    out.write(header)

                    BufferedInputStream(FileInputStream(targetFile)).use { fis ->
                        val buffer = ByteArray(8192)
                        while (true) {
                            val read = fis.read(buffer)
                            if (read <= 0) break
                            out.write(buffer, 0, read)
                        }
                    }
                    out.flush()
                } else {
                    sendTextResponse(sock, "404 Not Found", "text/plain; charset=utf-8", "Not Found")
                }
            } catch (_: Exception) {
            }
        }
    }

    private fun sendTextResponse(sock: Socket, status: String, contentType: String, body: String) {
        val out = BufferedOutputStream(sock.getOutputStream())
        val bytes = body.toByteArray(StandardCharsets.UTF_8)
        val header = (
            "HTTP/1.1 $status\\r\\n" +
            "Content-Type: $contentType\\r\\n" +
            "Content-Length: ${bytes.size}\\r\\n" +
            "Connection: close\\r\\n\\r\\n"
        ).toByteArray(StandardCharsets.UTF_8)
        out.write(header)
        out.write(bytes)
        out.flush()
    }

    private fun buildHtmlPage(): String {
        val items = StorageHelper.listRecordings(RecorderService.currentFile)
        val rows = StringBuilder()
        if (items.isEmpty()) {
            rows.append("<div class='empty'>Записей пока нет</div>")
        } else {
            for (item in items) {
                val name = item.file.name
                val encoded = URLEncoder.encode(name, "UTF-8").replace("+", "%20")
                val sizeKb = (item.file.length() / 1024L).coerceAtLeast(1L)
                val label = StorageHelper.formatListLabel(item)
                rows.append(
                    "<div class='row'>" +
                    "<div class='meta'><div class='title'>$label</div><div class='sub'>$name · ${sizeKb} КБ</div></div>" +
                    "<a class='btn' href='/download/$encoded'>Скачать</a>" +
                    "</div>"
                )
            }
        }

        return \"\"\"<!DOCTYPE html>
<html lang='ru'>
<head>
<meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<title>WatchRec</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 24px 16px;
    background: #000000;
    color: #ffffff;
    font-family: sans-serif;
  }
  .wrap { max-width: 560px; margin: 0 auto; }
  h1 { font-size: 20px; margin: 0 0 6px 0; font-weight: 700; }
  .path { font-size: 13px; color: #ffffff; opacity: 0.75; margin-bottom: 20px; }
  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    border: 1px solid #ffffff;
    border-radius: 999px;
    padding: 12px 18px;
    margin-bottom: 12px;
  }
  .title { font-size: 15px; font-weight: 600; }
  .sub { font-size: 12px; opacity: 0.7; margin-top: 2px; }
  .btn {
    background: #ffffff;
    color: #000000;
    text-decoration: none;
    font-weight: 700;
    font-size: 13px;
    padding: 9px 16px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .btn:active { background: #FF2A2A; color: #ffffff; }
  .empty {
    border: 1px solid #ffffff;
    border-radius: 16px;
    padding: 24px;
    text-align: center;
  }
</style>
</head>
<body>
<div class='wrap'>
  <h1>WatchRec</h1>
  <div class='path'>/Recordings/WatchRec</div>
  $rows
</div>
</body>
</html>\"\"\"
    }
}
""")

# 13. RecorderUiView.kt
with open("app/src/main/java/com/watchrec/voicerecorder/RecorderUiView.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import android.view.MotionEvent
import android.view.VelocityTracker
import android.view.View
import android.view.ViewConfiguration
import android.widget.OverScroller
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class RecorderUiView(
    context: Context,
    private val callbacks: Callbacks
) : View(context) {

    interface Callbacks {
        fun onToggleRecordClicked()
        fun onPlayStopClicked(item: RecordingItem)
        fun onDeleteConfirmed(item: RecordingItem)
        fun onToggleServerClicked()
        fun onStopPlaybackIfNeeded()
    }

    enum class ScreenMode {
        MAIN_PAGER,
        DETAIL,
        CONFIRM_DELETE
    }

    var currentPage: Int = 0
        private set

    var screenMode: ScreenMode = ScreenMode.MAIN_PAGER
        private set

    var isRecording: Boolean = false
        set(value) {
            field = value
            invalidate()
        }

    var recordings: List<RecordingItem> = emptyList()
        set(value) {
            field = value
            clampListScroll()
            invalidate()
        }

    var selectedItem: RecordingItem? = null
        private set

    var playingFilePath: String? = null
        set(value) {
            field = value
            invalidate()
        }

    var isServerRunning: Boolean = false
        set(value) {
            field = value
            invalidate()
        }

    var serverUrlText: String = "Сервер выключен"
        set(value) {
            field = value
            invalidate()
        }

    var hasPermissions: Boolean = true
        set(value) {
            field = value
            invalidate()
        }

    private val black = 0xFF000000.toInt()
    private val white = 0xFFFFFFFF.toInt()
    private val red = 0xFFFF2A2A.toInt()

    private val bgPaint = Paint().apply {
        color = black
        style = Paint.Style.FILL
    }

    private val whiteFillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        style = Paint.Style.FILL
    }

    private val whiteDimPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        alpha = 95
        style = Paint.Style.FILL
    }

    private val whiteStrokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        style = Paint.Style.STROKE
        strokeWidth = 3f
    }

    private val redFillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = red
        style = Paint.Style.FILL
    }

    private val blackIconPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = black
        style = Paint.Style.FILL
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }

    private val whiteIconStrokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }

    private val clockPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        textAlign = Paint.Align.CENTER
        typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
    }

    private val titleWhitePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        textAlign = Paint.Align.CENTER
        typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
    }

    private val subWhitePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = white
        textAlign = Paint.Align.CENTER
        typeface = Typeface.DEFAULT
    }

    private val pillTextPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = black
        textAlign = Paint.Align.CENTER
        typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
    }

    private val timeFormat = SimpleDateFormat("HH:mm", Locale.US)

    private val touchSlop = ViewConfiguration.get(context).scaledTouchSlop
    private val minFlingVelocity = ViewConfiguration.get(context).scaledMinimumFlingVelocity
    private val maxFlingVelocity = ViewConfiguration.get(context).scaledMaximumFlingVelocity
    private val scroller = OverScroller(context)
    private var velocityTracker: VelocityTracker? = null

    private var downX = 0f
    private var downY = 0f
    private var lastX = 0f
    private var lastY = 0f
    private var dragAxis = 0
    private var pageOffsetPx = 0f
    private var listScrollY = 0f

    private val pillHitBoxes = mutableListOf<Pair<RectF, RecordingItem>>()
    private val centerActionRect = RectF()
    private val leftCircleRect = RectF()
    private val rightCircleRect = RectF()
    private val serverBtnRect = RectF()

    private val clockTicker = object : Runnable {
        override fun run() {
            invalidate()
            postDelayed(this, 1000L)
        }
    }

    override fun onAttachedToWindow() {
        super.onAttachedToWindow()
        post(clockTicker)
    }

    override fun onDetachedFromWindow() {
        removeCallbacks(clockTicker)
        super.onDetachedFromWindow()
    }

    fun handleSystemBack(): Boolean {
        return when (screenMode) {
            ScreenMode.CONFIRM_DELETE -> {
                screenMode = ScreenMode.DETAIL
                invalidate()
                true
            }
            ScreenMode.DETAIL -> {
                callbacks.onStopPlaybackIfNeeded()
                selectedItem = null
                screenMode = ScreenMode.MAIN_PAGER
                invalidate()
                true
            }
            ScreenMode.MAIN_PAGER -> {
                if (currentPage != 0) {
                    currentPage = 0
                    pageOffsetPx = 0f
                    invalidate()
                    true
                } else {
                    false
                }
            }
        }
    }

    private fun clampListScroll() {
        val h = height.toFloat()
        if (h <= 0f) return
        val pillH = h * 0.175f
        val gap = h * 0.026f
        val totalContent = recordings.size * (pillH + gap)
        val viewport = h * 0.68f
        val maxScroll = max(0f, totalContent - viewport)
        listScrollY = listScrollY.coerceIn(0f, maxScroll)
    }

    override fun computeScroll() {
        if (scroller.computeScrollOffset()) {
            if (screenMode == ScreenMode.MAIN_PAGER) {
                if (dragAxis == 2 && currentPage == 1) {
                    listScrollY = scroller.currY.toFloat()
                    clampListScroll()
                } else {
                    pageOffsetPx = scroller.currX.toFloat()
                    if (scroller.isFinished) {
                        pageOffsetPx = 0f
                    }
                }
                postInvalidateOnAnimation()
            }
        }
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (velocityTracker == null) {
            velocityTracker = VelocityTracker.obtain()
        }
        velocityTracker?.addMovement(event)

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                if (!scroller.isFinished) {
                    scroller.abortAnimation()
                }
                downX = event.x
                downY = event.y
                lastX = event.x
                lastY = event.y
                dragAxis = 0
                return true
            }

            MotionEvent.ACTION_MOVE -> {
                val dxTotal = event.x - downX
                val dyTotal = event.y - downY

                if (dragAxis == 0) {
                    if (abs(dxTotal) > touchSlop || abs(dyTotal) > touchSlop) {
                        dragAxis = if (abs(dxTotal) >= abs(dyTotal)) 1 else 2
                    }
                }

                if (screenMode == ScreenMode.MAIN_PAGER) {
                    if (dragAxis == 1) {
                        val dx = event.x - lastX
                        pageOffsetPx += dx
                        val w = width.toFloat()
                        if (currentPage == 0 && pageOffsetPx > 0f) pageOffsetPx *= 0.25f
                        if (currentPage == 2 && pageOffsetPx < 0f) pageOffsetPx *= 0.25f
                        pageOffsetPx = pageOffsetPx.coerceIn(-w, w)
                        invalidate()
                    } else if (dragAxis == 2 && currentPage == 1) {
                        val dy = event.y - lastY
                        listScrollY -= dy
                        clampListScroll()
                        invalidate()
                    }
                }

                lastX = event.x
                lastY = event.y
                return true
            }

            MotionEvent.ACTION_UP -> {
                velocityTracker?.computeCurrentVelocity(1000, maxFlingVelocity.toFloat())
                val vx = velocityTracker?.xVelocity ?: 0f
                val vy = velocityTracker?.yVelocity ?: 0f

                if (dragAxis == 0) {
                    handleTap(event.x, event.y)
                } else if (screenMode == ScreenMode.MAIN_PAGER) {
                    if (dragAxis == 1) {
                        val w = width.toFloat().coerceAtLeast(1f)
                        var targetPage = currentPage
                        if (pageOffsetPx < -w * 0.24f || vx < -minFlingVelocity * 2f) {
                            targetPage = min(2, currentPage + 1)
                        } else if (pageOffsetPx > w * 0.24f || vx > minFlingVelocity * 2f) {
                            targetPage = max(0, currentPage - 1)
                        }

                        val startShift = if (targetPage != currentPage) {
                            val dir = targetPage - currentPage
                            currentPage = targetPage
                            pageOffsetPx + dir * w
                        } else {
                            pageOffsetPx
                        }

                        if (abs(startShift) > 1f) {
                            scroller.startScroll(startShift.roundToInt(), 0, (-startShift).roundToInt(), 0, 220)
                        } else {
                            pageOffsetPx = 0f
                        }
                        invalidate()
                    } else if (dragAxis == 2 && currentPage == 1) {
                        val h = height.toFloat()
                        val pillH = h * 0.175f
                        val gap = h * 0.026f
                        val maxScroll = max(0f, recordings.size * (pillH + gap) - h * 0.68f)
                        if (abs(vy) > minFlingVelocity && maxScroll > 0f) {
                            scroller.fling(
                                0,
                                listScrollY.roundToInt(),
                                0,
                                (-vy).roundToInt(),
                                0,
                                0,
                                0,
                                maxScroll.roundToInt()
                            )
                            invalidate()
                        }
                    }
                }

                velocityTracker?.recycle()
                velocityTracker = null
                return true
            }

            MotionEvent.ACTION_CANCEL -> {
                pageOffsetPx = 0f
                dragAxis = 0
                velocityTracker?.recycle()
                velocityTracker = null
                invalidate()
                return true
            }
        }
        return super.onTouchEvent(event)
    }

    private fun handleTap(x: Float, y: Float) {
        when (screenMode) {
            ScreenMode.MAIN_PAGER -> {
                when (currentPage) {
                    0 -> {
                        if (centerActionRect.contains(x, y)) {
                            callbacks.onToggleRecordClicked()
                        }
                    }
                    1 -> {
                        for ((rect, item) in pillHitBoxes) {
                            if (rect.contains(x, y)) {
                                selectedItem = item
                                screenMode = ScreenMode.DETAIL
                                invalidate()
                                return
                            }
                        }
                    }
                    2 -> {
                        if (serverBtnRect.contains(x, y)) {
                            callbacks.onToggleServerClicked()
                        }
                    }
                }
            }

            ScreenMode.DETAIL -> {
                val item = selectedItem ?: return
                if (isInsideCircle(x, y, leftCircleRect)) {
                    callbacks.onPlayStopClicked(item)
                } else if (isInsideCircle(x, y, rightCircleRect)) {
                    callbacks.onStopPlaybackIfNeeded()
                    screenMode = ScreenMode.CONFIRM_DELETE
                    invalidate()
                }
            }

            ScreenMode.CONFIRM_DELETE -> {
                val item = selectedItem ?: return
                if (isInsideCircle(x, y, leftCircleRect)) {
                    screenMode = ScreenMode.DETAIL
                    invalidate()
                } else if (isInsideCircle(x, y, rightCircleRect)) {
                    screenMode = ScreenMode.MAIN_PAGER
                    selectedItem = null
                    callbacks.onDeleteConfirmed(item)
                }
            }
        }
    }

    private fun isInsideCircle(x: Float, y: Float, rect: RectF): Boolean {
        val r = rect.width() * 0.54f
        return hypot(x - rect.centerX(), y - rect.centerY()) <= r
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        if (w <= 0f || h <= 0f) return

        canvas.drawRect(0f, 0f, w, h, bgPaint)

        when (screenMode) {
            ScreenMode.MAIN_PAGER -> {
                for (page in 0..2) {
                    val left = (page - currentPage) * w + pageOffsetPx
                    if (left > w || left + w < 0f) continue
                    canvas.save()
                    canvas.translate(left, 0f)
                    when (page) {
                        0 -> drawRecordPage(canvas, w, h)
                        1 -> drawListPage(canvas, w, h)
                        2 -> drawTransferPage(canvas, w, h)
                    }
                    canvas.restore()
                }
                drawPageDots(canvas, w, h)
            }

            ScreenMode.DETAIL -> {
                drawDetailScreen(canvas, w, h)
            }

            ScreenMode.CONFIRM_DELETE -> {
                drawConfirmDeleteScreen(canvas, w, h)
            }
        }
    }

    private fun drawTopClock(canvas: Canvas, w: Float, h: Float) {
        clockPaint.textSize = h * 0.062f
        val nowStr = timeFormat.format(Date())
        canvas.drawText(nowStr, w * 0.5f, h * 0.125f, clockPaint)
    }

    private fun drawRecordPage(canvas: Canvas, w: Float, h: Float) {
        drawTopClock(canvas, w, h)

        val cx = w * 0.5f
        val cy = h * 0.5f

        if (!isRecording) {
            val radius = w * 0.145f
            centerActionRect.set(cx - radius * 1.45f, cy - radius * 1.45f, cx + radius * 1.45f, cy + radius * 1.45f)
            canvas.drawCircle(cx, cy, radius, redFillPaint)
        } else {
            val halfSide = w * 0.115f
            centerActionRect.set(cx - halfSide * 1.6f, cy - halfSide * 1.6f, cx + halfSide * 1.6f, cy + halfSide * 1.6f)
            canvas.drawRect(cx - halfSide, cy - halfSide, cx + halfSide, cy + halfSide, whiteFillPaint)
        }

        if (!hasPermissions) {
            subWhitePaint.textSize = h * 0.042f
            canvas.drawText("Нажмите для выдачи прав", cx, h * 0.77f, subWhitePaint)
        }
    }

    private fun drawListPage(canvas: Canvas, w: Float, h: Float) {
        drawTopClock(canvas, w, h)
        pillHitBoxes.clear()

        val topClip = h * 0.17f
        val bottomClip = h * 0.87f

        if (recordings.isEmpty()) {
            subWhitePaint.textSize = h * 0.052f
            canvas.drawText("Нет записей", w * 0.5f, h * 0.52f, subWhitePaint)
            return
        }

        val pillLeft = w * 0.105f
        val pillRight = w * 0.895f
        val pillH = h * 0.175f
        val gap = h * 0.026f
        val rx = pillH * 0.5f

        pillTextPaint.textSize = h * 0.047f
        val fm = pillTextPaint.fontMetrics
        val textCenterOffset = -(fm.ascent + fm.descent) * 0.5f

        canvas.save()
        canvas.clipRect(0f, topClip, w, bottomClip)

        var y = topClip + h * 0.015f - listScrollY
        for (item in recordings) {
            val rect = RectF(pillLeft, y, pillRight, y + pillH)
            if (rect.bottom >= topClip && rect.top <= bottomClip) {
                canvas.drawRoundRect(rect, rx, rx, whiteFillPaint)
                val label = StorageHelper.formatListLabel(item)
                canvas.drawText(label, rect.centerX(), rect.centerY() + textCenterOffset, pillTextPaint)

                val visibleTop = max(rect.top, topClip)
                val visibleBottom = min(rect.bottom, bottomClip)
                if (visibleBottom > visibleTop) {
                    pillHitBoxes.add(RectF(rect.left, visibleTop, rect.right, visibleBottom) to item)
                }
            }
            y += pillH + gap
        }
        canvas.restore()

        val totalContent = recordings.size * (pillH + gap)
        val viewport = bottomClip - topClip
        if (totalContent > viewport) {
            val trackRect = RectF(w * 0.04f, h * 0.04f, w * 0.96f, h * 0.96f)
            whiteStrokePaint.strokeWidth = w * 0.012f
            whiteStrokePaint.strokeCap = Paint.Cap.ROUND
            whiteStrokePaint.alpha = 70
            canvas.drawArc(trackRect, -18f, 36f, false, whiteStrokePaint)

            val ratio = (viewport / totalContent).coerceIn(0.2f, 0.9f)
            val sweep = 36f * ratio
            val progress = (listScrollY / (totalContent - viewport)).coerceIn(0f, 1f)
            val startAngle = -18f + (36f - sweep) * progress
            whiteStrokePaint.alpha = 255
            canvas.drawArc(trackRect, startAngle, sweep, false, whiteStrokePaint)
        }
    }

    private fun drawTransferPage(canvas: Canvas, w: Float, h: Float) {
        drawTopClock(canvas, w, h)

        titleWhitePaint.textSize = h * 0.052f
        canvas.drawText("/Recordings/WatchRec", w * 0.5f, h * 0.30f, titleWhitePaint)

        subWhitePaint.textSize = h * 0.044f
        canvas.drawText(serverUrlText, w * 0.5f, h * 0.41f, subWhitePaint)

        val btnW = w * 0.66f
        val btnH = h * 0.165f
        val btnLeft = (w - btnW) * 0.5f
        val btnTop = h * 0.53f
        serverBtnRect.set(btnLeft, btnTop, btnLeft + btnW, btnTop + btnH)

        val btnPaint = if (isServerRunning) redFillPaint else whiteFillPaint
        canvas.drawRoundRect(serverBtnRect, btnH * 0.5f, btnH * 0.5f, btnPaint)

        val btnLabelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = if (isServerRunning) white else black
            textAlign = Paint.Align.CENTER
            textSize = h * 0.048f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        val fm = btnLabelPaint.fontMetrics
        val ty = serverBtnRect.centerY() - (fm.ascent + fm.descent) * 0.5f
        val label = if (isServerRunning) "Остановить 8080" else "Запустить 8080"
        canvas.drawText(label, serverBtnRect.centerX(), ty, btnLabelPaint)
    }

    private fun drawDetailScreen(canvas: Canvas, w: Float, h: Float) {
        val item = selectedItem ?: return

        titleWhitePaint.textSize = h * 0.056f
        canvas.drawText(StorageHelper.formatDetailDate(item), w * 0.5f, h * 0.30f, titleWhitePaint)
        canvas.drawText("${item.durationSec} seconds", w * 0.5f, h * 0.38f, titleWhitePaint)

        val radius = w * 0.115f
        val cy = h * 0.58f
        val leftCx = w * 0.34f
        val rightCx = w * 0.66f

        leftCircleRect.set(leftCx - radius, cy - radius, leftCx + radius, cy + radius)
        rightCircleRect.set(rightCx - radius, cy - radius, rightCx + radius, cy + radius)

        canvas.drawCircle(leftCx, cy, radius, whiteFillPaint)
        canvas.drawCircle(rightCx, cy, radius, whiteFillPaint)

        val isPlayingThis = playingFilePath == item.file.absolutePath
        if (isPlayingThis) {
            val sq = radius * 0.42f
            canvas.drawRect(leftCx - sq, cy - sq, leftCx + sq, cy + sq, blackIconPaint)
        } else {
            val playPath = Path().apply {
                moveTo(leftCx - radius * 0.26f, cy - radius * 0.42f)
                lineTo(leftCx + radius * 0.44f, cy)
                lineTo(leftCx - radius * 0.26f, cy + radius * 0.42f)
                close()
            }
            canvas.drawPath(playPath, blackIconPaint)
        }

        val bw = radius * 0.34f
        val bh = radius * 0.42f
        val bodyTop = cy - bh * 0.45f
        val bodyBottom = cy + bh * 0.95f
        val bodyPath = Path().apply {
            moveTo(rightCx - bw, bodyTop)
            lineTo(rightCx + bw, bodyTop)
            lineTo(rightCx + bw * 0.84f, bodyBottom)
            lineTo(rightCx - bw * 0.84f, bodyBottom)
            close()
        }
        canvas.drawPath(bodyPath, blackIconPaint)

        val lidY = bodyTop - radius * 0.13f
        canvas.drawRect(
            rightCx - bw * 1.15f,
            lidY - radius * 0.08f,
            rightCx + bw * 1.15f,
            lidY + radius * 0.05f,
            blackIconPaint
        )
        canvas.drawRect(
            rightCx - bw * 0.42f,
            lidY - radius * 0.20f,
            rightCx + bw * 0.42f,
            lidY - radius * 0.08f,
            blackIconPaint
        )
    }

    private fun drawConfirmDeleteScreen(canvas: Canvas, w: Float, h: Float) {
        titleWhitePaint.textSize = h * 0.058f
        canvas.drawText("Удалить запись?", w * 0.5f, h * 0.35f, titleWhitePaint)

        val radius = w * 0.115f
        val cy = h * 0.57f
        val leftCx = w * 0.34f
        val rightCx = w * 0.66f

        leftCircleRect.set(leftCx - radius, cy - radius, leftCx + radius, cy + radius)
        rightCircleRect.set(rightCx - radius, cy - radius, rightCx + radius, cy + radius)

        canvas.drawCircle(leftCx, cy, radius, whiteFillPaint)
        val crossPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = black
            style = Paint.Style.STROKE
            strokeWidth = radius * 0.14f
            strokeCap = Paint.Cap.ROUND
        }
        val d = radius * 0.34f
        canvas.drawLine(leftCx - d, cy - d, leftCx + d, cy + d, crossPaint)
        canvas.drawLine(leftCx + d, cy - d, leftCx - d, cy + d, crossPaint)

        canvas.drawCircle(rightCx, cy, radius, redFillPaint)
        whiteIconStrokePaint.strokeWidth = radius * 0.15f
        val checkPath = Path().apply {
            moveTo(rightCx - radius * 0.38f, cy + radius * 0.02f)
            lineTo(rightCx - radius * 0.10f, cy + radius * 0.32f)
            lineTo(rightCx + radius * 0.42f, cy - radius * 0.28f)
        }
        canvas.drawPath(checkPath, whiteIconStrokePaint)
    }

    private fun drawPageDots(canvas: Canvas, w: Float, h: Float) {
        val dotR = w * 0.0115f
        val spacing = w * 0.042f
        val cy = h * 0.925f
        val startX = w * 0.5f - spacing

        for (i in 0..2) {
            val paint = if (i == currentPage) whiteFillPaint else whiteDimPaint
            canvas.drawCircle(startX + i * spacing, cy, dotR, paint)
        }
    }
}
""")

# 14. MainActivity.kt
with open("app/src/main/java/com/watchrec/voicerecorder/MainActivity.kt", "w", encoding="utf-8") as f:
    f.write("""package com.watchrec.voicerecorder

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.Settings
import android.view.KeyEvent
import androidx.activity.ComponentActivity
import androidx.core.content.ContextCompat

class MainActivity : ComponentActivity(), RecorderUiView.Callbacks {

    companion object {
        const val EXTRA_FROM_NOTIFICATION = "from_notification"
        private const val REQ_PERMISSIONS = 201
    }

    private lateinit var uiView: RecorderUiView
    private val httpServer = LocalHttpServer(8080)
    private var mediaPlayer: MediaPlayer? = null

    private val stateListener: (Boolean) -> Unit = { recording ->
        runOnUiThread {
            uiView.isRecording = recording
            refreshRecordingsList()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        uiView = RecorderUiView(this, this)
        setContentView(uiView)

        RecorderService.addStateListener(stateListener)

        handleLaunchIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleLaunchIntent(intent)
    }

    private fun handleLaunchIntent(launchIntent: Intent?) {
        val fromNotification = launchIntent?.getBooleanExtra(EXTRA_FROM_NOTIFICATION, false) == true
        val permsOk = hasAllRequiredPermissions()
        uiView.hasPermissions = permsOk

        if (!permsOk) {
            requestMissingPermissions()
            refreshRecordingsList()
            return
        }

        if (!RecorderService.isRecording && !fromNotification) {
            startRecordingServiceAndHide()
        } else {
            uiView.isRecording = RecorderService.isRecording
            refreshRecordingsList()
        }
    }

    private fun startRecordingServiceAndHide() {
        val serviceIntent = Intent(this, RecorderService::class.java).apply {
            action = RecorderService.ACTION_START
        }
        ContextCompat.startForegroundService(this, serviceIntent)
        Haptics.vibrateStart(this)
        uiView.isRecording = true
        moveTaskToBack(true)
    }

    override fun onResume() {
        super.onResume()
        uiView.hasPermissions = hasAllRequiredPermissions()
        uiView.isRecording = RecorderService.isRecording
        updateServerUi()
        refreshRecordingsList()
    }

    override fun onDestroy() {
        RecorderService.removeStateListener(stateListener)
        stopPlayback()
        httpServer.stop()
        super.onDestroy()
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_STEM_1 ||
            keyCode == KeyEvent.KEYCODE_STEM_2 ||
            keyCode == KeyEvent.KEYCODE_STEM_3 ||
            keyCode == KeyEvent.KEYCODE_STEM_PRIMARY
        ) {
            return true
        }
        return super.onKeyDown(keyCode, event)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (!uiView.handleSystemBack()) {
            @Suppress("DEPRECATION")
            super.onBackPressed()
        }
    }

    private fun hasAllRequiredPermissions(): Boolean {
        val audioGranted = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        val storageGranted = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Environment.isExternalStorageManager()
        } else {
            checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED
        }
        return audioGranted && storageGranted
    }

    private fun requestMissingPermissions() {
        val toRequest = mutableListOf<String>()
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            toRequest.add(Manifest.permission.RECORD_AUDIO)
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            toRequest.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R &&
            checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED
        ) {
            toRequest.add(Manifest.permission.WRITE_EXTERNAL_STORAGE)
        }

        if (toRequest.isNotEmpty()) {
            requestPermissions(toRequest.toTypedArray(), REQ_PERMISSIONS)
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && !Environment.isExternalStorageManager()) {
            openAllFilesAccessSettings()
        }
    }

    private fun openAllFilesAccessSettings() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            try {
                val intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION).apply {
                    data = Uri.parse("package:$packageName")
                }
                startActivity(intent)
            } catch (_: Exception) {
                try {
                    startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
                } catch (_: Exception) {
                }
            }
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_PERMISSIONS) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && !Environment.isExternalStorageManager()) {
                openAllFilesAccessSettings()
            }
            uiView.hasPermissions = hasAllRequiredPermissions()
            refreshRecordingsList()
        }
    }

    private fun refreshRecordingsList() {
        if (!hasAllRequiredPermissions()) {
            uiView.recordings = emptyList()
            return
        }
        uiView.recordings = StorageHelper.listRecordings(RecorderService.currentFile)
    }

    override fun onToggleRecordClicked() {
        if (!hasAllRequiredPermissions()) {
            requestMissingPermissions()
            return
        }

        if (RecorderService.isRecording) {
            val stopIntent = Intent(this, RecorderService::class.java).apply {
                action = RecorderService.ACTION_STOP
            }
            startService(stopIntent)
            uiView.isRecording = false
        } else {
            stopPlayback()
            val startIntent = Intent(this, RecorderService::class.java).apply {
                action = RecorderService.ACTION_START
            }
            ContextCompat.startForegroundService(this, startIntent)
            Haptics.vibrateStart(this)
            uiView.isRecording = true
        }
    }

    override fun onPlayStopClicked(item: RecordingItem) {
        val path = item.file.absolutePath
        if (uiView.playingFilePath == path) {
            stopPlayback()
            return
        }

        stopPlayback()
        try {
            val player = MediaPlayer().apply {
                setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                setDataSource(path)
                setOnCompletionListener {
                    stopPlayback()
                }
                prepare()
                start()
            }
            mediaPlayer = player
            uiView.playingFilePath = path
        } catch (_: Exception) {
            stopPlayback()
        }
    }

    override fun onStopPlaybackIfNeeded() {
        stopPlayback()
    }

    private fun stopPlayback() {
        try {
            mediaPlayer?.stop()
        } catch (_: Exception) {
        }
        try {
            mediaPlayer?.reset()
            mediaPlayer?.release()
        } catch (_: Exception) {
        }
        mediaPlayer = null
        uiView.playingFilePath = null
    }

    override fun onDeleteConfirmed(item: RecordingItem) {
        stopPlayback()
        try {
            if (item.file.exists()) {
                item.file.delete()
            }
        } catch (_: Exception) {
        }
        refreshRecordingsList()
    }

    override fun onToggleServerClicked() {
        if (!hasAllRequiredPermissions()) {
            requestMissingPermissions()
            return
        }
        if (httpServer.isRunning) {
            httpServer.stop()
        } else {
            httpServer.start()
        }
        updateServerUi()
    }

    private fun updateServerUi() {
        uiView.isServerRunning = httpServer.isRunning
        if (httpServer.isRunning) {
            val ip = httpServer.getDeviceIpAddress()
            uiView.serverUrlText = if (ip != null) "http://$ip:8080" else "Включите Wi-Fi на часах"
        } else {
            uiView.serverUrlText = "HTTP-сервер выключен"
        }
    }
}
""")
