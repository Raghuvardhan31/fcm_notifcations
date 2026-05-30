# Project Documentation – Firebase Cloud Messaging (FCM) Integration

## Overview
This Flutter project (**`chess`**) now receives push notifications via **Firebase Cloud Messaging** and displays them in the Android notification tray regardless of the app's state (foreground, background, or terminated).

---
## 1. Firebase Project Setup

1. **Create a Firebase project** in the Firebase console.
2. **Add an Android app** to the project:
   - Package name: **`com.example.chess`** (replace with your actual package).
   - Register the app and download the generated **`google-services.json`** file.
3. **Place `google-services.json`** in:
   ```
   <project_root>/android/app/google-services.json
   ```
4. In **`android/build.gradle`** add the Google Services classpath:
   ```gradle
   dependencies {
       classpath 'com.google.gms:google-services:4.4.0'
   }
   ```
5. In **`android/app/build.gradle`** apply the plugin at the bottom:
   ```gradle
   apply plugin: 'com.google.gms.google-services'
   ```
6. Enable **Firebase Cloud Messaging** in the console (Messaging → Settings).

---
## 2. Flutter Dependencies (pubspec.yaml)
```yaml
dependencies:
  flutter:
    sdk: flutter
  firebase_core: ^4.1.0
  firebase_messaging: ^16.0.1
  flutter_local_notifications: ^19.4.2
  http: ^1.2.2
```
Run:
```
flutter pub get
```
---
## 3. Android Manifest Adjustments
`android/app/src/main/AndroidManifest.xml`
```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
          xmlns:tools="http://schemas.android.com/tools"
          package="com.example.chess">
    <!-- Permission needed for Android 13+ -->
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>

    <application>
        ...
        <!-- Firebase Messaging service -->
        <service
            android:name="io.flutter.plugins.firebase.messaging.FlutterFirebaseMessagingService"
            android:exported="true"
            tools:replace="android:exported">
            <intent-filter>
                <action android:name="com.google.firebase.MESSAGING_EVENT"/>
            </intent-filter>
        </service>
    </application>
</manifest>
```
The `tools:replace="android:exported"` attribute resolves the manifest‑merge conflict introduced by the newer `firebase_messaging` plugin (required for Android 12+).
---
## 4. Notification Service (Dart)
**File:** `lib/notification_service.dart`
```dart
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter/material.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

class NotificationService {
  NotificationService._privateConstructor();
  static final NotificationService _instance = NotificationService._privateConstructor();
  static NotificationService get instance => _instance;

  final FlutterLocalNotificationsPlugin _flutterLocalNotificationsPlugin =
      FlutterLocalNotificationsPlugin();

  static const String _channelId = 'default_channel';
  static const String _channelName = 'Default';
  static const String _channelDescription = 'Default notification channel';

  Future<void> init() async {
    const AndroidInitializationSettings androidInitSettings =
        AndroidInitializationSettings('@mipmap/ic_launcher'); // launcher icon
    const InitializationSettings initSettings = InitializationSettings(
      android: androidInitSettings,
    );
    await _flutterLocalNotificationsPlugin.initialize(initSettings,
        onDidReceiveNotificationResponse: (NotificationResponse response) {
      // handle tap if needed
    });

    const AndroidNotificationChannel channel = AndroidNotificationChannel(
      _channelId,
      _channelName,
      description: _channelDescription,
      importance: Importance.high,
    );
    await _flutterLocalNotificationsPlugin
        .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
        ?.createNotificationChannel(channel);
  }

  Future<void> showNotification({
    required String? title,
    required String? body,
    String? payload,
  }) async {
    const AndroidNotificationDetails androidDetails = AndroidNotificationDetails(
      _channelId,
      _channelName,
      channelDescription: _channelDescription,
      priority: Priority.high,
      importance: Importance.high,
    );
    const NotificationDetails platformDetails = NotificationDetails(
      android: androidDetails,
    );
    await _flutterLocalNotificationsPlugin.show(
      0,
      title ?? 'Notification',
      body ?? '',
      platformDetails,
      payload: payload,
    );
  }

  // Helper for both foreground and background messages
  Future<void> handleMessage(RemoteMessage message) async {
    final title = message.notification?.title;
    final body = message.notification?.body;
    await showNotification(title: title, body: body);
  }
}
```
The service:
- Creates a **high‑importance notification channel**.
- Shows a notification using the **launcher icon** (`@mipmap/ic_launcher`).
- Provides `handleMessage` to be called from Firebase callbacks.
---
## 5. Main Entry Point (Dart)
**File:** `lib/main.dart`
```dart
import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'login_page.dart';
import 'notification_service.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  await Firebase.initializeApp();
  await NotificationService.instance.init();
  await NotificationService.instance.handleMessage(message);
}

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp();
  await NotificationService.instance.init();
  FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);
  print('Firebase Initialized Successfully');
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      debugShowCheckedModeBanner: false,
      home: LoginPage(),
    );
  }
}
```
- Registers a **background handler** that runs even when the app is terminated.
- Initializes the `NotificationService` once at startup.
---
## 6. Foreground Message Handling (Login Page)
**File:** `lib/login_page.dart`
```dart
// ... existing imports
import 'notification_service.dart';

// Inside _LoginPageState.setupFCM()
FirebaseMessaging.onMessage.listen((RemoteMessage message) async {
  await NotificationService.instance.handleMessage(message);
});
```
Now every message received while the app is in the foreground is displayed in the notification tray.
---
## 7. How a Notification Is Triggered
### 7.1 From Firebase Console (manual testing)
1. Open **Firebase Console → Cloud Messaging**.
2. Click **“Send your first message”**.
3. Fill **Title** and **Body** (e.g., *“Hello”*, *“Test push”*).
4. Target **Android** → **App** → your `com.example.chess`.
5. Click **Send**.
   - The console sends a **notification‑payload** (`{ "notification": { "title": "…", "body": "…" } }`).
   - Android automatically displays the notification via the system UI **or**, if the app is in the foreground, the Dart `onMessage` listener forwards it to `NotificationService` which posts the same tray notification.

### 7.2 From a backend server (HTTP v1 API)
```bash
# Example using curl (replace <SERVER_KEY> and <FCM_TOKEN>)
curl -X POST -H "Authorization: Bearer <SERVER_KEY>" \
     -H "Content-Type: application/json" \
     https://fcm.googleapis.com/v1/projects/<PROJECT_ID>/messages:send \
     -d '{
          "message": {
            "token": "<FCM_TOKEN>",
            "notification": {"title": "Server Trigger", "body": "Hello from backend"},
            "android": {"priority": "high"}
          }
        }'
```
- **`<FCM_TOKEN>`** is the device registration token printed in the app (`fcmToken`).
- The **notification payload** ensures Android posts the notification automatically; the Dart handler still receives the same data for any additional processing you might need.
---
## 8. End‑to‑End Flow Summary
```mermaid
flowchart TD
    A[Firebase Console / Backend] -->|FCM Message| B[Google FCM Service]
    B --> C[Device OS]
    C --> D[FlutterFirebaseMessagingService (Kotlin/Java plugin)]
    D -->|passes RemoteMessage| E[Flutter Engine]
    E --> F[NotificationService.handleMessage]
    F --> G[flutter_local_notifications plugin]
    G --> H[Android Notification Tray]
```
1. **FCM** receives the message and delivers it to the device.
2. The **plugin’s service** (`FlutterFirebaseMessagingService`) forwards the message to the Dart side.
3. `NotificationService.handleMessage` extracts title/body and uses `flutter_local_notifications` to post a tray notification.
---
## 9. Things to Verify
- **Permissions:** Android 13+ requires the **`POST_NOTIFICATIONS`** runtime permission; the app requests it via `FirebaseMessaging.instance.requestPermission()` (already called in `setupFCM`).
- **Channel existence:** The channel is created on app start; if you change the channel ID, update it in both the Dart code and any native code you might add.
- **Custom icon (optional):** Replace `@mipmap/ic_launcher` in `AndroidInitializationSettings` with your own icon (e.g., `@mipmap/ic_custom_notification`). Ensure the resource exists in `android/app/src/main/res/mipmap-*`.
---
## 10. Quick Checklist for New Developers
- [ ] Firebase project created and `google-services.json` placed correctly.
- [ ] `pubspec.yaml` dependencies added and `flutter pub get` executed.
- [ ] Android manifest contains `POST_NOTIFICATIONS` permission and the service definition with `tools:replace`.
- [ ] `NotificationService` (singleton) present in `lib/notification_service.dart`.
- [ ] `main.dart` registers background handler and initializes the service.
- [ ] `login_page.dart` registers foreground listener that calls `NotificationService.instance.handleMessage`.
- [ ] Run `flutter clean && flutter pub get && flutter run` on a device/emulator.
- [ ] Test using the Firebase console or an HTTP request; verify the notification appears both in foreground and background.
---
## 11. References
- **Firebase Messaging for Flutter:** https://firebase.flutter.dev/docs/messaging/overview
- **flutter_local_notifications:** https://pub.dev/packages/flutter_local_notifications
- **Android Notification Channels:** https://developer.android.com/training/notify-user/channels

---
*Document generated on 2026‑05‑30.*
