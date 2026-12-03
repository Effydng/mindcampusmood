import 'package:flutter/material.dart';

import '../api.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// One post with its comments, a box to reply, and a Report option.
class PostDetailScreen extends StatefulWidget {
  final int postId;

  const PostDetailScreen({super.key, required this.postId});

  @override
  State<PostDetailScreen> createState() => _PostDetailScreenState();
}

class _PostDetailScreenState extends State<PostDetailScreen> {
  late Future<dynamic> _future;
  final TextEditingController _comment = TextEditingController();
  bool _sending = false;

  @override
  void initState() {
    super.initState();
    _future = Api.get('/posts/${widget.postId}');
  }

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  void _reload() {
    setState(() {
      _future = Api.get('/posts/${widget.postId}');
    });
  }

  Future<void> _sendComment() async {
    final String text = _comment.text.trim();
    if (text.isEmpty) return;
    setState(() => _sending = true);
    try {
      final dynamic result = await Api.post(
        '/posts/${widget.postId}/comments',
        {'body': text},
      );
      final dynamic notice = (result as Map<String, dynamic>)['support_notice'];
      final bool showSupport =
          notice is Map && notice['show_support_resources'] == true;
      _comment.clear();
      if (!mounted) return;
      setState(() => _sending = false);
      _reload();
      if (showSupport) await showSupportNotice(context);
    } catch (e) {
      if (!mounted) return;
      setState(() => _sending = false);
      showSnack(context, cleanError(e));
    }
  }

  Future<void> _report() async {
    try {
      await Api.post(
        '/posts/${widget.postId}/report',
        {'reason': 'reported by a student'},
      );
      if (!mounted) return;
      showSnack(context, 'Thank you. A moderator will review this post.');
    } catch (e) {
      if (!mounted) return;
      showSnack(context, cleanError(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: softAppBar(
        'Post',
        actions: [
          PopupMenuButton<String>(
            onSelected: (value) {
              if (value == 'report') _report();
            },
            itemBuilder: (context) => const [
              PopupMenuItem(value: 'report', child: Text('Report this post')),
            ],
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: FutureView(
              future: _future,
              onRetry: _reload,
              builder: (data) {
                final Map<String, dynamic> post = data as Map<String, dynamic>;
                final List<dynamic> comments = post['comments'] as List<dynamic>;
                final bool isQuestion = post['kind'] == 'question';
                return ListView(
                  padding: const EdgeInsets.only(top: 4, bottom: 16),
                  children: [
                    SoftCard(
                      padding: const EdgeInsets.all(18),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Pill(
                            isQuestion ? '❓ Question' : '💡 Peer Tip',
                            isQuestion ? kButter : kMint,
                          ),
                          const SizedBox(height: 10),
                          Text(
                            post['title'].toString(),
                            style: const TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.w800,
                              color: kInk,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '${post['author']} · ${timeAgo(post['created_at'] as String?)}',
                            style: const TextStyle(
                              fontSize: 12,
                              color: Colors.black45,
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            post['body'].toString(),
                            style: const TextStyle(fontSize: 16, height: 1.4),
                          ),
                        ],
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.fromLTRB(20, 14, 20, 4),
                      child: Text(
                        '💬 ${comments.length} comments',
                        style: const TextStyle(
                          fontWeight: FontWeight.w700,
                          color: kInk,
                        ),
                      ),
                    ),
                    if (comments.isEmpty)
                      const Padding(
                        padding: EdgeInsets.fromLTRB(20, 8, 20, 0),
                        child: Text(
                          'No comments yet. Say something kind. 💛',
                          style: TextStyle(color: Colors.black54),
                        ),
                      ),
                    for (final dynamic c in comments)
                      SoftCard(
                        color: kMint,
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              (c as Map<String, dynamic>)['body'].toString(),
                              style: const TextStyle(fontSize: 15),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              '${c['author']} · ${timeAgo(c['created_at'] as String?)}',
                              style: const TextStyle(
                                fontSize: 12,
                                color: Colors.black54,
                              ),
                            ),
                          ],
                        ),
                      ),
                  ],
                );
              },
            ),
          ),
          Container(
            color: Colors.white,
            child: SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
                child: Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _comment,
                        decoration: InputDecoration(
                          hintText: 'Write a supportive comment...',
                          filled: true,
                          fillColor: kBackground,
                          isDense: true,
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 16,
                            vertical: 12,
                          ),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(24),
                            borderSide: BorderSide.none,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton.filled(
                      onPressed: _sending ? null : _sendComment,
                      icon: const Icon(Icons.send),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
