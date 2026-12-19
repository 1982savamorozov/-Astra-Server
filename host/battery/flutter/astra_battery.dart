import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Android-only, on-demand local battery snapshot. No background polling.
class AstraBatteryPage extends StatefulWidget {
  const AstraBatteryPage({super.key});

  @override
  State<AstraBatteryPage> createState() => _AstraBatteryPageState();
}

class _AstraBatteryPageState extends State<AstraBatteryPage> {
  static const _channel = MethodChannel('tech.lolli.toolbox/main_chan');
  Map<dynamic, dynamic>? _sample;
  bool _busy = false;
  bool _failed = false;

  Future<void> _read() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _failed = false;
      _sample = null;
    });
    Map<dynamic, dynamic>? sample;
    try {
      final value = await _channel
          .invokeMethod<Object?>('astraBatterySnapshot')
          .timeout(const Duration(seconds: 5));
      if (value is Map) sample = value;
    } on PlatformException {
      // Do not expose platform exception details.
    } on MissingPluginException {
      // Unsupported platform or an older native build.
    } on TimeoutException {
      // No response is not a valid reading.
    }
    if (!mounted) return;
    setState(() {
      _sample = sample;
      _failed = sample == null;
      _busy = false;
    });
  }

  String _number(String key, String unit, {int decimals = 0}) {
    final value = _sample?[key];
    if (value is! num || !value.isFinite) return '—';
    return '${value.toStringAsFixed(decimals)} $unit';
  }

  @override
  Widget build(BuildContext context) {
    final ru = Localizations.localeOf(context).languageCode == 'ru';
    String tr(String en, String ruText) => ru ? ruText : en;
    final sample = _sample;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(tr('Local device battery', 'Батарея этого устройства'),
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 8),
        Text(tr('Read-only. No background monitoring or charge control.',
            'Только чтение. Без фонового мониторинга и управления зарядкой.')),
        const SizedBox(height: 12),
        FilledButton(onPressed: _busy ? null : _read,
            child: Text(_busy ? tr('Reading…', 'Чтение…') : tr('Read battery', 'Проверить батарею'))),
        if (_failed) Text(tr('Battery data unavailable', 'Данные батареи недоступны')),
        if (sample != null) ...[
          if (sample['present'] != true)
            Text(tr('Battery presence not confirmed', 'Наличие батареи не подтверждено')),
          ListTile(title: Text(tr('Charge', 'Заряд')), trailing: Text(_number('levelPercent', '%', decimals: 1))),
          ListTile(title: Text(tr('Temperature', 'Температура')), trailing: Text(_number('temperatureC', '°C', decimals: 1))),
          ListTile(title: Text(tr('Voltage', 'Напряжение')), trailing: Text(_number('voltageMv', tr('mV', 'мВ')))),
          ListTile(title: Text(tr('Current', 'Ток')), trailing: Text(_number('currentUa', tr('µA', 'мкА')))),
          ListTile(title: Text(tr('Average current', 'Средний ток')), trailing: Text(_number('averageCurrentUa', tr('µA', 'мкА')))),
          Text(tr('Current sign is reported by Android; it does not determine charging status.',
              'Знак тока передаётся Android; по нему не определяется состояние зарядки.')),
        ],
      ],
    );
  }
}
