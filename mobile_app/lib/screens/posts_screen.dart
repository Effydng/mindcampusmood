import 'package:flutter/material.dart';

import '../api.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/post_tile.dart';
import 'new_post_screen.dart';
import 'post_detail_screen.dart';

/// Posts (Peer Tips and questions) inside one Support Circle.
class PostsScreen extends StatefulWidget {
  final Map<String, dynamic> circle;

  const PostsScreen({super.key, required this.circle});

  @override
  State<PostsScreen> createState() => _PostsScreenState();
}

class _PostsScreenState extends State<PostsScreen> {
  late Future<dynamic> _future;

  int get _circleId => (widget.circle['id'] as num).toInt();

  @override
  void initState() {
    super.initState();
    _future = Api.get('/circles/$_circleId/posts');
  }

  void _reload() {
    setState(() {
      _future = Api.get('/circles/$_circleId/posts');
    });
  }

  @override
  Widget build(BuildContext context) {
    final String name = widget.circle['name'].toString();
    final CircleLook look = circleLook(name, _circleId);
    return Scaffold(
      appBar: softAppBar('${look.emoji} $name'),
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: kTeal,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.edit),
        label: const Text('New post'),
        onPressed: () async {
          final bool? posted = await Navigator.of(context).push<bool>(
            MaterialPageRoute<bool>(
              builder: (_) => NewPostScreen(
                circleId: _circleId,
                circleName: name,
              ),
            ),
          );
          if (posted == true) _reload();
        },
      ),
      body: FutureView(
        future: _future,
        onRetry: _reload,
        builder: (data) {
          final Map<String, dynamic> page = data as Map<String, dynamic>;
          final List<dynamic> posts = page['posts'] as List<dynamic>;
          if (posts.isEmpty) {
            return const EmptyState(
              emoji: '🌱',
              message:
                  'No posts yet. Be the first to share a tip or ask a question.',
            );
          }
          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: ListView.builder(
              padding: const EdgeInsets.only(top: 8, bottom: 96),
              itemCount: posts.length,
              itemBuilder: (context, i) {
                final Map<String, dynamic> post =
                    posts[i] as Map<String, dynamic>;
                return PostTile(
                  post: post,
                  onTap: () async {
                    await Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => PostDetailScreen(
                          postId: (post['id'] as num).toInt(),
                        ),
                      ),
                    );
                    _reload();
                  },
                );
              },
            ),
          );
        },
      ),
    );
  }
}
