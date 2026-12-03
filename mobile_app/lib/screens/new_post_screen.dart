import 'package:flutter/material.dart';

import '../api.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Form for writing a new Peer Tip or question.
class NewPostScreen extends StatefulWidget {
  final int circleId;
  final String circleName;

  const NewPostScreen({
    super.key,
    required this.circleId,
    required this.circleName,
  });

  @override
  State<NewPostScreen> createState() => _NewPostScreenState();
}

class _NewPostScreenState extends State<NewPostScreen> {
  final TextEditingController _title = TextEditingController();
  final TextEditingController _body = TextEditingController();
  String _kind = 'tip';
  bool _busy = false;

  @override
  void dispose() {
    _title.dispose();
    _body.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final String title = _title.text.trim();
    final String body = _body.text.trim();
    if (title.isEmpty || body.isEmpty) {
      showSnack(context, 'Please write a title and a message.');
      return;
    }
    setState(() => _busy = true);
    try {
      final dynamic result = await Api.post(
        '/circles/${widget.circleId}/posts',
        {'title': title, 'body': body, 'kind': _kind},
      );
      final dynamic notice = (result as Map<String, dynamic>)['support_notice'];
      final bool showSupport =
          notice is Map && notice['show_support_resources'] == true;
      if (!mounted) return;
      if (showSupport) {
        await showSupportNotice(context);
      }
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      showSnack(context, cleanError(e));
    }
  }

  InputDecoration _field(String label, {bool hint = false}) {
    return InputDecoration(
      labelText: label,
      alignLabelWithHint: hint,
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: BorderSide.none,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: softAppBar('New post in ${widget.circleName}'),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            children: [
              ChoiceChip(
                label: const Text('💡 Peer Tip'),
                selected: _kind == 'tip',
                selectedColor: kMint,
                onSelected: (_) => setState(() => _kind = 'tip'),
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                label: const Text('❓ Question'),
                selected: _kind == 'question',
                selectedColor: kButter,
                onSelected: (_) => setState(() => _kind = 'question'),
              ),
            ],
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _title,
            maxLength: 150,
            decoration: _field('Title'),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _body,
            maxLines: 6,
            decoration: _field('Your message', hint: true),
          ),
          const SizedBox(height: 8),
          SoftCard(
            color: kLilac,
            margin: EdgeInsets.zero,
            padding: const EdgeInsets.all(14),
            child: const Text(
              '🔒 You will appear under a made-up name. '
              'Your real identity is never shown.',
              style: TextStyle(color: kInk),
            ),
          ),
          const SizedBox(height: 20),
          FilledButton(
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(52),
              shape: const StadiumBorder(),
            ),
            onPressed: _busy ? null : _submit,
            child: Text(_busy ? 'Posting...' : 'Post'),
          ),
        ],
      ),
    );
  }
}
