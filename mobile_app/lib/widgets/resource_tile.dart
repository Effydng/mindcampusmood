import 'package:flutter/material.dart';

import '../theme.dart';

/// One item from the self-help library.
class ResourceTile extends StatelessWidget {
  final Map<String, dynamic> resource;

  const ResourceTile({super.key, required this.resource});

  String _emoji(String type) {
    switch (type) {
      case 'video':
        return '🎬';
      case 'audio':
        return '🎧';
      case 'exercise':
        return '🧘';
      default:
        return '📖';
    }
  }

  @override
  Widget build(BuildContext context) {
    final String title = resource['title'].toString();
    final String summary = resource['summary'].toString();
    final String type = resource['content_type'].toString();
    final List<dynamic> tags = resource['tags'] as List<dynamic>;
    final String tagText = tags.map((t) => '#$t').join('  ');

    return SoftCard(
      onTap: () {
        showDialog<void>(
          context: context,
          builder: (ctx) => AlertDialog(
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(26),
            ),
            title: Text(title),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(summary),
                const SizedBox(height: 8),
                Text(tagText),
                const SizedBox(height: 8),
                SelectableText(resource['url'].toString()),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(),
                child: const Text('Close'),
              ),
            ],
          ),
        );
      },
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          EmojiBadge(_emoji(type), softColorFor(type), size: 50),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: kInk,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  summary,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: Colors.black54),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final dynamic t in tags)
                      Pill('#$t', softColorFor(t.toString())),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
