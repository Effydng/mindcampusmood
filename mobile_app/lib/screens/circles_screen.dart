import 'package:flutter/material.dart';

import '../api.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'posts_screen.dart';

/// List of Support Circles (topic rooms such as Exam Stress).
class CirclesScreen extends StatefulWidget {
  const CirclesScreen({super.key});

  @override
  State<CirclesScreen> createState() => _CirclesScreenState();
}

class _CirclesScreenState extends State<CirclesScreen> {
  late Future<dynamic> _future;

  @override
  void initState() {
    super.initState();
    _future = Api.get('/circles');
  }

  void _reload() {
    setState(() {
      _future = Api.get('/circles');
    });
  }

  @override
  Widget build(BuildContext context) {
    return FutureView(
      future: _future,
      onRetry: _reload,
      builder: (data) {
        final List<dynamic> circles = data as List<dynamic>;
        if (circles.isEmpty) {
          return const EmptyState(
            emoji: '🌱',
            message: 'No Support Circles yet.',
          );
        }
        return RefreshIndicator(
          onRefresh: () async => _reload(),
          child: ListView.builder(
            padding: const EdgeInsets.only(top: 4, bottom: 24),
            itemCount: circles.length + 1,
            itemBuilder: (context, i) {
              if (i == 0) {
                return const ScreenIntro(
                  title: 'Find your circle 🌿',
                  subtitle:
                      'Pick a topic and share anonymously. Everyone here is a fellow student.',
                );
              }
              final Map<String, dynamic> circle =
                  circles[i - 1] as Map<String, dynamic>;
              final int count = (circle['post_count'] as num).toInt();
              final CircleLook look = circleLook(
                circle['name'].toString(),
                (circle['id'] as num).toInt(),
              );
              return SoftCard(
                onTap: () async {
                  await Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => PostsScreen(circle: circle),
                    ),
                  );
                  _reload();
                },
                child: Row(
                  children: [
                    EmojiBadge(look.emoji, look.color),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            circle['name'].toString(),
                            style: const TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w700,
                              color: kInk,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            circle['description'].toString(),
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(color: Colors.black54),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    Pill('$count posts', look.color),
                  ],
                ),
              );
            },
          ),
        );
      },
    );
  }
}
