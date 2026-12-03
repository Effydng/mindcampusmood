import 'package:flutter/material.dart';

import '../theme.dart';

/// Turns an error into a message a student can understand.
String cleanError(Object error) {
  final text = error.toString();
  if (text.contains('Failed to fetch') ||
      text.contains('ClientException') ||
      text.contains('XMLHttpRequest')) {
    return 'Cannot reach the server. Is the backend running (python run.py)?';
  }
  return text.replaceFirst('Exception: ', '');
}

/// "5 min ago", "3 h ago", "2 days ago".
String timeAgo(String? iso) {
  if (iso == null) return '';
  final time = DateTime.tryParse(iso);
  if (time == null) return '';
  final diff = DateTime.now().toUtc().difference(time.toUtc());
  if (diff.inMinutes < 1) return 'just now';
  if (diff.inMinutes < 60) return '${diff.inMinutes} min ago';
  if (diff.inHours < 24) return '${diff.inHours} h ago';
  return '${diff.inDays} days ago';
}

void showSnack(BuildContext context, String message) {
  ScaffoldMessenger.of(context).showSnackBar(
    SnackBar(
      content: Text(message),
      behavior: SnackBarBehavior.floating,
    ),
  );
}

/// Shown after a student shares something the checker marked as concerning.
Future<void> showSupportNotice(BuildContext context) {
  return showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(26)),
      icon: const Text('💛', style: TextStyle(fontSize: 40)),
      title: const Text('You are not alone'),
      content: const Text(
        'Thank you for sharing. It sounds like things may be hard right now. '
        'You can talk to a campus counselor at any time. A counselor or '
        'moderator may take a look at this post so that they can help and '
        'keep the community supportive.',
      ),
      actions: [
        FilledButton(
          onPressed: () => Navigator.of(ctx).pop(),
          child: const Text('OK'),
        ),
      ],
    ),
  );
}

class Loading extends StatelessWidget {
  const Loading({super.key});

  @override
  Widget build(BuildContext context) {
    return const Center(child: CircularProgressIndicator());
  }
}

/// A friendly message for empty lists.
class EmptyState extends StatelessWidget {
  final String emoji;
  final String message;

  const EmptyState({super.key, required this.emoji, required this.message});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(emoji, style: const TextStyle(fontSize: 48)),
            const SizedBox(height: 12),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(color: Colors.black54, fontSize: 15),
            ),
          ],
        ),
      ),
    );
  }
}

class ErrorView extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;

  const ErrorView({super.key, required this.message, required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('☁️', style: TextStyle(fontSize: 48)),
            const SizedBox(height: 12),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            FilledButton(onPressed: onRetry, child: const Text('Try again')),
          ],
        ),
      ),
    );
  }
}

/// Shows a spinner while loading, an error with a retry button if it fails,
/// and calls [builder] with the data when it works.
class FutureView extends StatelessWidget {
  final Future<dynamic> future;
  final VoidCallback onRetry;
  final Widget Function(dynamic data) builder;

  const FutureView({
    super.key,
    required this.future,
    required this.onRetry,
    required this.builder,
  });

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<dynamic>(
      future: future,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const Loading();
        }
        if (snapshot.hasError) {
          return ErrorView(
            message: cleanError(snapshot.error!),
            onRetry: onRetry,
          );
        }
        return builder(snapshot.data);
      },
    );
  }
}

/// A big friendly heading used at the top of lists.
class ScreenIntro extends StatelessWidget {
  final String title;
  final String subtitle;

  const ScreenIntro({super.key, required this.title, required this.subtitle});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 6),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w800,
              color: kInk,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            subtitle,
            style: const TextStyle(color: Colors.black54, fontSize: 14),
          ),
        ],
      ),
    );
  }
}
