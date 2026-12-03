import 'package:flutter/material.dart';

import '../api.dart';
import '../screens/stress_session_screen.dart';
import '../theme.dart';

/// The card at the top of the app that appears when an exam period is near.
/// It disappears when Stress Session Mode is off.
class StressBanner extends StatefulWidget {
  const StressBanner({super.key});

  @override
  State<StressBanner> createState() => _StressBannerState();
}

class _StressBannerState extends State<StressBanner> {
  late Future<dynamic> _future;

  @override
  void initState() {
    super.initState();
    _future = Api.get('/stress-session');
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<dynamic>(
      future: _future,
      builder: (context, snapshot) {
        if (!snapshot.hasData) return const SizedBox.shrink();
        final Map<String, dynamic> data =
            snapshot.data as Map<String, dynamic>;
        if (data['active'] != true) return const SizedBox.shrink();

        final Map<String, dynamic> period =
            data['period'] as Map<String, dynamic>;
        final int days = (data['days_until_start'] as num).toInt();
        final String message = data['phase'] == 'preparing'
            ? '${period['name']} starts in $days days. Tap for support to prepare.'
            : '${period['name']} is on now. Tap for support during exams.';
        final BorderRadius radius = BorderRadius.circular(22);

        return Padding(
          padding: const EdgeInsets.fromLTRB(14, 6, 14, 4),
          child: Material(
            color: Colors.transparent,
            child: Ink(
              decoration: BoxDecoration(
                borderRadius: radius,
                gradient: const LinearGradient(
                  colors: [Color(0xFFCDEBE5), kLilac],
                  begin: Alignment.centerLeft,
                  end: Alignment.centerRight,
                ),
              ),
              child: InkWell(
                borderRadius: radius,
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => StressSessionScreen(data: data),
                    ),
                  );
                },
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      const Text('🌸', style: TextStyle(fontSize: 30)),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Stress Session Mode',
                              style: TextStyle(
                                fontWeight: FontWeight.w800,
                                color: kInk,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              message,
                              style: const TextStyle(
                                fontSize: 13,
                                color: kInk,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.chevron_right, color: kInk),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
