import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:vidfetch/main.dart';
import 'package:vidfetch/services/download_manager.dart';
import 'package:vidfetch/services/notification_service.dart';
import 'package:vidfetch/services/settings_service.dart';

void main() {
  testWidgets('a share fills the download field on launch and from another tab',
      (tester) async {
    SharedPreferences.setMockInitialValues({});
    final settings = SettingsService(await SharedPreferences.getInstance());
    final manager = DownloadManager(
      settings: settings,
      notifications: NotificationService(),
    );
    late MockStreamHandlerEventSink share;
    tester.binding.defaultBinaryMessenger.setMockStreamHandler(
      const EventChannel('vidfetch/sharedText'),
      MockStreamHandler.inline(onListen: (_, events) {
        share = events;
        share.success('Watch this! https://example.org/one');
      }),
    );
    await tester.pumpWidget(MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: settings),
        ChangeNotifierProvider.value(value: manager),
      ],
      child: const MaterialApp(home: RootShell()),
    ));
    await tester.pumpAndSettle();
    expect(find.text('https://example.org/one'), findsOneWidget);
    await tester.tap(find.text('Queue'));
    await tester.pumpAndSettle();
    share.success('New video\nhttps://example.org/two');
    await tester.pumpAndSettle();
    expect(tester.widget<NavigationBar>(find.byType(NavigationBar)).selectedIndex, 0);
    expect(find.text('https://example.org/two'), findsOneWidget);
    expect(manager.tasks, isEmpty);
  }, variant: TargetPlatformVariant.only(TargetPlatform.android));
}
