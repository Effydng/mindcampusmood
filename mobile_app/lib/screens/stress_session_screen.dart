import 'package:flutter/material.dart';

import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/post_tile.dart';
import '../widgets/resource_tile.dart';
import 'post_detail_screen.dart';
import 'posts_screen.dart';

/// Stress Session Mode: support picked for the current exam period.
/// The data comes from the backend (/stress-session) and is passed in.
class StressSessionScreen extends StatelessWidget {
  final Map<String, dynamic> data;

  const StressSessionScreen({super.key, required this.data});

  Widget _heading(String text) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 4),
      child: Text(
        text,
        style: const TextStyle(
          fontSize: 17,
          fontWeight: FontWeight.w800,
          color: kInk,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final Map<String, dynamic> period = data['period'] as Map<String, dynamic>;
    final List<dynamic> circles = data['recommended_circles'] as List<dynamic>;
    final List<dynamic> resources =
        data['recommended_resources'] as List<dynamic>;
    final List<dynamic> posts = data['highlighted_posts'] as List<dynamic>;
    final int days = (data['days_until_start'] as num).toInt();
    final String headline = data['phase'] == 'preparing'
        ? '${period['name']} starts in $days days'
        : '${period['name']} is on now';

    return Scaffold(
      appBar: softAppBar('Stress Session Mode'),
      body: ListView(
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 6, 14, 0),
            child: Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(24),
                gradient: const LinearGradient(
                  colors: [Color(0xFFCDEBE5), kLilac],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('🌸', style: TextStyle(fontSize: 34)),
                  const SizedBox(height: 8),
                  Text(
                    headline,
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w800,
                      color: kInk,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Exams can feel heavy. Here are circles, tips and '
                    'resources that other students find helpful at this time.',
                    style: TextStyle(color: kInk),
                  ),
                ],
              ),
            ),
          ),
          _heading('🤗 Support Circles for this time'),
          if (circles.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 20, vertical: 8),
              child: Text('None right now.'),
            ),
          ...circles.map<Widget>((dynamic c) {
            final Map<String, dynamic> circle = c as Map<String, dynamic>;
            final CircleLook look = circleLook(
              circle['name'].toString(),
              (circle['id'] as num).toInt(),
            );
            return SoftCard(
              padding: const EdgeInsets.all(14),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => PostsScreen(circle: circle),
                  ),
                );
              },
              child: Row(
                children: [
                  EmojiBadge(look.emoji, look.color, size: 46),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          circle['name'].toString(),
                          style: const TextStyle(
                            fontWeight: FontWeight.w700,
                            color: kInk,
                          ),
                        ),
                        Text(
                          circle['description'].toString(),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: Colors.black54),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            );
          }),
          _heading('📖 Self-help resources'),
          if (resources.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 20, vertical: 8),
              child: Text('None right now.'),
            ),
          for (final dynamic r in resources)
            ResourceTile(resource: r as Map<String, dynamic>),
          _heading('🔥 Popular posts'),
          if (posts.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 20, vertical: 8),
              child: Text('No recent posts yet.'),
            ),
          for (final dynamic p in posts)
            PostTile(
              post: p as Map<String, dynamic>,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => PostDetailScreen(
                      postId: (p['id'] as num).toInt(),
                    ),
                  ),
                );
              },
            ),
          _heading('💬 Need to talk to someone?'),
          SoftCard(
            color: kRose,
            padding: const EdgeInsets.all(16),
            onTap: () => showSnack(
              context,
              'This will open the Counseling & Mood Tracking module.',
            ),
            child: const Row(
              children: [
                Text('🩺', style: TextStyle(fontSize: 30)),
                SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Campus counseling services',
                        style: TextStyle(
                          fontWeight: FontWeight.w700,
                          color: kInk,
                        ),
                      ),
                      Text(
                        'Book an appointment, anonymously if you prefer.',
                        style: TextStyle(color: kInk),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
