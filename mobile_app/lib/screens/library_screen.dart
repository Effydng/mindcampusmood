import 'package:flutter/material.dart';

import '../api.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/resource_tile.dart';

/// The tagged self-help library. Tap a topic chip to filter.
class LibraryScreen extends StatefulWidget {
  const LibraryScreen({super.key});

  @override
  State<LibraryScreen> createState() => _LibraryScreenState();
}

class _LibraryScreenState extends State<LibraryScreen> {
  String? _tag;
  late Future<dynamic> _tags;
  late Future<dynamic> _resources;

  @override
  void initState() {
    super.initState();
    _tags = Api.get('/resources/tags');
    _resources = Api.get('/resources');
  }

  void _load() {
    setState(() {
      _tags = Api.get('/resources/tags');
      _resources = _fetchResources();
    });
  }

  Future<dynamic> _fetchResources() {
    final String? tag = _tag;
    if (tag == null) return Api.get('/resources');
    return Api.get('/resources?tag=${Uri.encodeQueryComponent(tag)}');
  }

  void _select(String? tag) {
    setState(() {
      _tag = tag;
      _resources = _fetchResources();
    });
  }

  Widget _chip(String label, bool selected, VoidCallback onTap) {
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      selectedColor: kMint,
      backgroundColor: Colors.white,
      onSelected: (_) => onTap(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const ScreenIntro(
          title: 'Little tools for hard days 🧘',
          subtitle: 'Pick a topic to find tips, exercises and short reads.',
        ),
        FutureBuilder<dynamic>(
          future: _tags,
          builder: (context, snapshot) {
            if (!snapshot.hasData) return const SizedBox(height: 8);
            final List<dynamic> tags = snapshot.data as List<dynamic>;
            return SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
              child: Row(
                children: [
                  _chip('All', _tag == null, () => _select(null)),
                  for (final dynamic t in tags)
                    Padding(
                      padding: const EdgeInsets.only(left: 8),
                      child: _chip(
                        t.toString(),
                        _tag == t.toString(),
                        () => _select(t.toString()),
                      ),
                    ),
                ],
              ),
            );
          },
        ),
        Expanded(
          child: FutureView(
            future: _resources,
            onRetry: _load,
            builder: (data) {
              final List<dynamic> items = data as List<dynamic>;
              if (items.isEmpty) {
                return const EmptyState(
                  emoji: '🍃',
                  message: 'Nothing here yet.',
                );
              }
              return ListView.builder(
                padding: const EdgeInsets.only(bottom: 16),
                itemCount: items.length,
                itemBuilder: (context, i) => ResourceTile(
                  resource: items[i] as Map<String, dynamic>,
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
