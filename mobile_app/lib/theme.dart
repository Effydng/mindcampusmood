import 'package:flutter/material.dart';

// MindCampus look: calm teal and soft pastels, with friendly rounded shapes.

const Color kTeal = Color(0xFF3F8F8B);
const Color kBackground = Color(0xFFF4F8F7);
const Color kInk = Color(0xFF24413F);
const Color kMint = Color(0xFFD5EFE8);
const Color kPeach = Color(0xFFFFE1D0);
const Color kLilac = Color(0xFFE6DEFB);
const Color kButter = Color(0xFFFFF0BF);
const Color kSky = Color(0xFFD9ECFB);
const Color kRose = Color(0xFFFBDDE6);

const List<Color> kSoftColors = [kMint, kPeach, kLilac, kButter, kSky, kRose];

ThemeData buildTheme() {
  return ThemeData(
    useMaterial3: true,
    colorSchemeSeed: kTeal,
    scaffoldBackgroundColor: kBackground,
  );
}

/// The same pastel colour every time for the same word (used for tag pills).
Color softColorFor(String text) {
  int sum = 0;
  for (final int unit in text.codeUnits) {
    sum += unit;
  }
  return kSoftColors[sum % kSoftColors.length];
}

/// Emoji and colour for a Support Circle, chosen from its name.
class CircleLook {
  final String emoji;
  final Color color;
  const CircleLook(this.emoji, this.color);
}

CircleLook circleLook(String name, int index) {
  final String n = name.toLowerCase();
  if (n.contains('exam') || n.contains('study')) {
    return const CircleLook('📚', kPeach);
  }
  if (n.contains('sleep')) return const CircleLook('🌙', kLilac);
  if (n.contains('lonel') || n.contains('homesick') || n.contains('friend')) {
    return const CircleLook('🤝', kSky);
  }
  if (n.contains('anx') || n.contains('calm') || n.contains('stress')) {
    return const CircleLook('🌿', kMint);
  }
  if (n.contains('money') || n.contains('financ')) {
    return const CircleLook('💰', kButter);
  }
  const List<CircleLook> fallbacks = [
    CircleLook('🌱', kMint),
    CircleLook('☀️', kButter),
    CircleLook('🦦', kSky),
    CircleLook('🌸', kRose),
    CircleLook('🍀', kLilac),
  ];
  return fallbacks[index % fallbacks.length];
}

/// A rounded card with a soft shadow. Used instead of the plain Card.
class SoftCard extends StatelessWidget {
  final Widget child;
  final Color color;
  final VoidCallback? onTap;
  final EdgeInsetsGeometry margin;
  final EdgeInsetsGeometry padding;

  const SoftCard({
    super.key,
    required this.child,
    this.color = Colors.white,
    this.onTap,
    this.margin = const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
    this.padding = const EdgeInsets.all(16),
  });

  @override
  Widget build(BuildContext context) {
    final BorderRadius radius = BorderRadius.circular(22);
    return Padding(
      padding: margin,
      child: DecoratedBox(
        decoration: BoxDecoration(
          borderRadius: radius,
          boxShadow: const [
            BoxShadow(
              color: Color(0x14000000),
              blurRadius: 14,
              offset: Offset(0, 5),
            ),
          ],
        ),
        child: Material(
          color: color,
          borderRadius: radius,
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: onTap,
            child: Padding(padding: padding, child: child),
          ),
        ),
      ),
    );
  }
}

/// A small rounded label, for example "Peer Tip" or "#sleep".
class Pill extends StatelessWidget {
  final String text;
  final Color color;

  const Pill(this.text, this.color, {super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        text,
        style: const TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w600,
          color: kInk,
        ),
      ),
    );
  }
}

/// A coloured rounded square with an emoji inside.
class EmojiBadge extends StatelessWidget {
  final String emoji;
  final Color color;
  final double size;

  const EmojiBadge(this.emoji, this.color, {super.key, this.size = 52});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Text(emoji, style: TextStyle(fontSize: size * 0.5)),
    );
  }
}

AppBar softAppBar(String title, {List<Widget>? actions}) {
  return AppBar(
    title: Text(
      title,
      style: const TextStyle(fontWeight: FontWeight.w700, color: kInk),
    ),
    backgroundColor: kBackground,
    surfaceTintColor: Colors.transparent,
    scrolledUnderElevation: 0,
    elevation: 0,
    centerTitle: false,
    iconTheme: const IconThemeData(color: kInk),
    actions: actions,
  );
}
