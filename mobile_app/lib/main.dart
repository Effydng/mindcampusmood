import 'package:flutter/material.dart';

import 'screens/mood_counseling_screen.dart';
import 'theme.dart';

void main() => runApp(const MindCampusApp());

class MindCampusApp extends StatelessWidget {
  const MindCampusApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'MindCampus',
      debugShowCheckedModeBanner: false,
      theme: buildTheme(),
      home: const MoodCounselingScreen(),
    );
  }
}