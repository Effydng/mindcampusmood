import 'dart:convert';

import 'package:http/http.dart' as http;

/// Talks to the Peer Support backend (the Flask server you start with
/// `python run.py`).
class Api {
  static const String baseUrl = 'http://127.0.0.1:5001/api';

  // Temporary identity. When the User Management module is ready, the real
  // anonymous token and role will come from login instead of these two lines.
  static const String token = 'demo-student-1';
  static const String role = 'student';

  static Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        'X-Anon-Token': token,
        'X-Role': role,
      };

  static Future<dynamic> get(String path) async {
    final res = await http.get(Uri.parse('$baseUrl$path'), headers: _headers);
    return _decode(res);
  }

  static Future<dynamic> post(String path, Map<String, dynamic> body) async {
    final res = await http.post(
      Uri.parse('$baseUrl$path'),
      headers: _headers,
      body: jsonEncode(body),
    );
    return _decode(res);
  }

  static dynamic _decode(http.Response res) {
    final dynamic data = res.body.isEmpty ? null : jsonDecode(res.body);
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return data;
    }
    String message = 'Something went wrong (${res.statusCode})';
    if (data is Map && data['error'] != null) {
      message = data['error'].toString();
    }
    throw Exception(message);
  }
}
