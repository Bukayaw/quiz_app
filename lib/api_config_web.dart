import 'package:web/web.dart' as web;

class ApiConfig {
  static const String _configuredBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
  );

  static String get baseUrl {
    final configuredBaseUrl = _configuredBaseUrl.trim();

    if (configuredBaseUrl.isNotEmpty) {
      return configuredBaseUrl.replaceFirst(RegExp(r'/+$'), '');
    }

    final hostname = web.window.location.hostname.toLowerCase();

    if (hostname == 'localhost' || hostname == '127.0.0.1') {
      return 'http://127.0.0.1:8001';
    }

    return 'https://quiz-app-e4m7.onrender.com';
  }
}
