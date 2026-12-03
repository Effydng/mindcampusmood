import 'package:flutter/material.dart';

import '../theme.dart';
import '../widgets/stress_banner.dart';
import 'circles_screen.dart';
import 'library_screen.dart';

/// Main screen: the Stress Session banner on top, and two tabs below.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;

  final List<Widget> _pages = const [
    CirclesScreen(),
    LibraryScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: softAppBar(
        _index == 0 ? 'Peer Support Community' : 'Self-Help Resources',
      ),
      body: Column(
        children: [
          const StressBanner(),
          Expanded(child: IndexedStack(index: _index, children: _pages)),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        backgroundColor: Colors.white,
        indicatorColor: kMint,
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.forum_outlined),
            selectedIcon: Icon(Icons.forum),
            label: 'Community',
          ),
          NavigationDestination(
            icon: Icon(Icons.menu_book_outlined),
            selectedIcon: Icon(Icons.menu_book),
            label: 'Self-help',
          ),
        ],
      ),
    );
  }
}
