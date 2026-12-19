import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:server_box/view/page/setting/astra_battery.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('tech.lolli.toolbox/main_chan');
  final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
  tearDown(() => messenger.setMockMethodCallHandler(channel, null));

  testWidgets('reads only on request and preserves unavailable values', (tester) async {
    tester.view.physicalSize = const Size(800, 1000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    var calls = 0;
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls++;
      expect(call.method, 'astraBatterySnapshot');
      expect(call.arguments, isNull);
      return <String, Object?>{
        'present': true, 'levelPercent': 55.0, 'temperatureC': null,
        'voltageMv': 3900, 'currentUa': -100, 'averageCurrentUa': 0,
      };
    });
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: AstraBatteryPage())));
    expect(calls, 0);
    await tester.tap(find.text('Read battery'));
    await tester.pumpAndSettle();
    expect(calls, 1);
    expect(find.text('55.0 %'), findsOneWidget);
    expect(find.text('—'), findsOneWidget);
    expect(find.text('-100 µA'), findsOneWidget);
    expect(find.text('0 µA'), findsOneWidget);
  });

  testWidgets('platform failure is visible without raw exception', (tester) async {
    messenger.setMockMethodCallHandler(channel, (_) async {
      throw PlatformException(code: 'UNAVAILABLE', message: 'private fixture');
    });
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: AstraBatteryPage())));
    await tester.tap(find.text('Read battery'));
    await tester.pumpAndSettle();
    expect(find.text('Battery data unavailable'), findsOneWidget);
    expect(find.text('private fixture'), findsNothing);
  });
}
