import 'package:flutter/material.dart';

import '../theme.dart';
import 'common.dart';

/// One post in a list: kind, title, a short preview, who wrote it
/// (pseudonym) and when.
class PostTile extends StatelessWidget {
  final Map<String, dynamic> post;
  final VoidCallback onTap;

  const PostTile({super.key, required this.post, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final bool isQuestion = post['kind'] == 'question';
    final String author = post['author'].toString();
    final String when = timeAgo(post['created_at'] as String?);
    final int comments = (post['comment_count'] as num).toInt();

    return SoftCard(
      onTap: onTap,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Pill(
                isQuestion ? '❓ Question' : '💡 Peer Tip',
                isQuestion ? kButter : kMint,
              ),
              const Spacer(),
              Text(
                when,
                style: const TextStyle(fontSize: 12, color: Colors.black45),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            post['title'].toString(),
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: kInk,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            post['body'].toString(),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(color: Colors.black54),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              const Icon(Icons.person_outline, size: 16, color: Colors.black45),
              const SizedBox(width: 4),
              Flexible(
                child: Text(
                  author,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 12, color: Colors.black54),
                ),
              ),
              const SizedBox(width: 14),
              const Icon(Icons.chat_bubble_outline,
                  size: 15, color: Colors.black45),
              const SizedBox(width: 4),
              Text(
                '$comments',
                style: const TextStyle(fontSize: 12, color: Colors.black54),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
