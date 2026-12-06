import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

const String _kApiBase = 'http://127.0.0.1:5000/api/v1';

const Color _kInk = Color(0xFF1E293B);
const Color _kTeal = Color(0xFF0F766E);
const Color _kMint = Color(0xFFD1FAE5);
const Color _kLilac = Color(0xFFEDE9FE);
const Color _kPeach = Color(0xFFFFEDD5);
const Color _kButter = Color(0xFFFEF3C7);
const Color _kSky = Color(0xFFE0F2FE);

Color _tagColor(String tag) {
  switch (tag) {
    case 'Anxious':
      return _kLilac;
    case 'Stressed':
      return _kPeach;
    case 'Tired':
      return _kButter;
    case 'Calm':
      return _kMint;
    case 'Hopeful':
      return _kSky;
    default:
      return _kSky;
  }
}

Widget _sectionCard({required Color color, required Widget child}) {
  return Card(
    color: color,
    elevation: 1,
    margin: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    child: Padding(
      padding: const EdgeInsets.all(14),
      child: child,
    ),
  );
}

Widget _statusPill(String label, Color bgColor) {
  return Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(
      color: bgColor,
      borderRadius: BorderRadius.circular(20),
    ),
    child: Text(
      label,
      style: const TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w600,
        color: _kInk,
      ),
    ),
  );
}

class MoodCounselingScreen extends StatefulWidget {
  const MoodCounselingScreen({super.key});

  @override
  State<MoodCounselingScreen> createState() => _MoodCounselingScreenState();
}

class _MoodCounselingScreenState extends State<MoodCounselingScreen> {
  final String _anonToken = 'demo-student-1';

  int _selectedMoodScore = 2;
  String _selectedMoodTag = 'Anxious';
  final TextEditingController _journalController = TextEditingController();
  final TextEditingController _reasonController = TextEditingController();
  final TextEditingController _realNameController = TextEditingController();
  final TextEditingController _matricNoController = TextEditingController();
  final TextEditingController _chatController = TextEditingController();

  final List<String> _moodTags = const [
    'Anxious',
    'Stressed',
    'Tired',
    'Calm',
    'Hopeful',
  ];

  List<dynamic> _moodLogs = [];
  bool _isSustainedLowMood = false;
  String _trendSummary = 'Loading mood trend...';

  List<dynamic> _slots = [];
  String? _selectedSlotId;

  String _disclosureMode = 'anonymous';
  bool _isIdentityDisclosedInChat = false;
  int? _activeApptId;
  int? _activeSessionId;
  String _appointmentStatus = 'None';
  String _moodSnapshot = '';

  List<dynamic> _messages = [];

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        'X-Anon-Token': _anonToken,
      };

  Map<String, dynamic> _extractPayload(Map<String, dynamic> raw) {
    final inner = raw['data'];
    if (inner is Map<String, dynamic>) {
      return inner;
    }
    return raw;
  }

  String _slotKey(dynamic s) {
    return (s['slot_id'] ?? s['id'] ?? '').toString();
  }

  @override
  void initState() {
    super.initState();
    _loadInitialData();
  }

  @override
  void dispose() {
    _journalController.dispose();
    _reasonController.dispose();
    _realNameController.dispose();
    _matricNoController.dispose();
    _chatController.dispose();
    super.dispose();
  }

  Future<void> _loadInitialData() async {
    await Future.wait([
      _fetchMoodTrend(),
      _fetchSlots(),
      _fetchAppointments(),
    ]);
  }

Future<void> _fetchMoodTrend() async {
    try {
      final res = await http.get(
        Uri.parse('$_kApiBase/mood/trend?anon_token=$_anonToken&days=7'),
        headers: _headers,
      );
      if (res.statusCode == 200) {
        final raw = jsonDecode(res.body) as Map<String, dynamic>;
        final data = _extractPayload(raw);
        final referral =
            (data['referral_check'] as Map<String, dynamic>?) ??
                (raw['referral_check'] as Map<String, dynamic>?) ??
                {};
        setState(() {
          _moodLogs = (data['logs'] as List<dynamic>?) ??
              (raw['logs'] as List<dynamic>?) ??
              [];
          _isSustainedLowMood = referral['triggered'] == true;
          _trendSummary = (referral['summary'] as String?) ??
              'Loaded ${_moodLogs.length} recent mood logs.';
        });
      }
    } catch (e) {
      _showSnack('Failed to load mood trend: $e');
    }
  }

  Future<void> _fetchSlots() async {
    try {
      final res = await http.get(
        Uri.parse('$_kApiBase/counseling/slots'),
        headers: _headers,
      );
      if (res.statusCode == 200) {
        final raw = jsonDecode(res.body) as Map<String, dynamic>;
        final data = _extractPayload(raw);
        final list = (data['slots'] as List<dynamic>?) ??
            (raw['slots'] as List<dynamic>?) ??
            [];
        setState(() {
          _slots = list;
          if (_slots.isNotEmpty) {
            final firstKey = _slotKey(_slots.first);
            final exists = _slots.any((item) => _slotKey(item) == _selectedSlotId);
            _selectedSlotId = exists ? _selectedSlotId : firstKey;
          } else {
            _selectedSlotId = null;
          }
        });
      }
    } catch (e) {
      _showSnack('Failed to load slots: $e');
    }
  }

  Future<void> _fetchAppointments() async {
    try {
      final res = await http.get(
      Uri.parse('$_kApiBase/counseling/appointments?anon_token=$_anonToken'),
        headers: _headers,
      );
      if (res.statusCode == 200) {
        final raw = jsonDecode(res.body) as Map<String, dynamic>;
        final data = _extractPayload(raw);
        final list = (data['appointments'] as List<dynamic>?) ??
            (raw['appointments'] as List<dynamic>?) ??
            [];
        if (list.isNotEmpty) {
          final latest = list.first as Map<String, dynamic>;
          setState(() {
            _activeApptId =
                (latest['appointment_id'] ?? latest['id']) as int?;
            _activeSessionId =
                (latest['session_id'] ?? latest['chat_session_id']) as int?;
            _appointmentStatus = (latest['status'] as String?) ?? 'pending';
            _moodSnapshot =
                (latest['mood_summary_snapshot'] as String?) ?? '';
            _isIdentityDisclosedInChat =
                latest['is_identity_disclosed'] == true;
          });
          if (_activeSessionId != null) {
            await _fetchMessages(_activeSessionId!);
          }
        }
      }
    } catch (e) {
      _showSnack('Failed to load appointments: $e');
    }
  }

  Future<void> _fetchMessages(int sessionId) async {
    try {
      final res = await http.get(
        Uri.parse('$_kApiBase/counseling/chat/$sessionId/messages'),
        headers: _headers,
      );
      if (res.statusCode == 200) {
        final raw = jsonDecode(res.body) as Map<String, dynamic>;
        final data = _extractPayload(raw);
        setState(() {
          _messages = (data['messages'] as List<dynamic>?) ??
              (raw['messages'] as List<dynamic>?) ??
              [];
          _isIdentityDisclosedInChat = data['is_identity_disclosed'] == true ||
              raw['is_identity_disclosed'] == true;
        });
      }
    } catch (e) {
      _showSnack('Failed to load messages: $e');
    }
  }

  Future<void> _saveMoodLog() async {
    try {
      final res = await http.post(
        Uri.parse('$_kApiBase/mood/logs'),
        headers: _headers,
        body: jsonEncode({
          'anon_token': _anonToken,
          'mood_score': _selectedMoodScore,
          'mood_tag': _selectedMoodTag,
          'journal_text': _journalController.text.trim(),
        }),
      );
      if (res.statusCode == 200 || res.statusCode == 201) {
        _journalController.clear();
        _showSnack('Mood log saved to database.');
        await _fetchMoodTrend();
      } else {
        _showSnack('Save failed (${res.statusCode}): ${res.body}');
      }
    } catch (e) {
      _showSnack('Network error: $e');
    }
  }

  Future<void> _submitAppointment() async {
    if (_selectedSlotId == null || _selectedSlotId!.isEmpty) {
      _showSnack('No available slot selected.');
      return;
    }
    if (_disclosureMode == 'identified' &&
        (_realNameController.text.trim().isEmpty ||
            _matricNoController.text.trim().isEmpty)) {
      _showSnack('Please enter your full name and matric number.');
      return;
    }

    try {
      final res = await http.post(
        Uri.parse('$_kApiBase/counseling/appointments'),
        headers: _headers,
        body: jsonEncode({
          'anon_token': _anonToken,
          'slot_id': int.tryParse(_selectedSlotId!) ?? _selectedSlotId,
          'disclosure_mode': _disclosureMode,
          'student_real_name': _realNameController.text.trim(),
          'student_matric_no': _matricNoController.text.trim(),
          'reason_note': _reasonController.text.trim(),
        }),
      );
      if (res.statusCode == 200 || res.statusCode == 201) {
        final raw = jsonDecode(res.body) as Map<String, dynamic>;
        final data = _extractPayload(raw);
        setState(() {
          _activeApptId =
              (data['appointment_id'] ?? data['id']) as int?;
          _activeSessionId =
              (data['session_id'] ?? data['chat_session_id']) as int?;
          _appointmentStatus = (data['status'] as String?) ?? 'pending';
          _moodSnapshot =
              (data['mood_summary_snapshot'] as String?) ?? '';
          _isIdentityDisclosedInChat = _disclosureMode == 'identified';
        });
        _showSnack('Appointment created (ID: $_activeApptId).');
        await _fetchSlots();
        if (_activeSessionId != null) {
          await _fetchMessages(_activeSessionId!);
        }
      } else {
        _showSnack('Booking failed (${res.statusCode}): ${res.body}');
      }
    } catch (e) {
      _showSnack('Network error: $e');
    }
  }

  Future<void> _discloseIdentityInChat() async {
    if (_activeSessionId == null) {
      _showSnack('Please book an appointment first to start a chat session.');
      return;
    }
    if (_realNameController.text.trim().isEmpty ||
        _matricNoController.text.trim().isEmpty) {
      _showSnack(
        'Enter your Full Name and Matric Number above before disclosing identity.',
      );
      return;
    }

    try {
      final res = await http.post(
        Uri.parse(
          '$_kApiBase/counseling/chat/$_activeSessionId/disclose-identity',
        ),
        headers: _headers,
        body: jsonEncode({
          'anon_token': _anonToken,
          'student_real_name': _realNameController.text.trim(),
          'student_matric_no': _matricNoController.text.trim(),
        }),
      );
      if (res.statusCode == 200 || res.statusCode == 201) {
        setState(() => _isIdentityDisclosedInChat = true);
        _showSnack('Identity disclosed for this chat session.');
        await _fetchMessages(_activeSessionId!);
      } else {
        _showSnack('Disclosure failed (${res.statusCode}): ${res.body}');
      }
    } catch (e) {
      _showSnack('Network error: $e');
    }
  }

  Future<void> _sendChatMessage() async {
    final String text = _chatController.text.trim();
    if (text.isEmpty) return;
    if (_activeSessionId == null) {
      _showSnack('Please book an appointment first to open a chat session.');
      return;
    }

    try {
      final res = await http.post(
        Uri.parse('$_kApiBase/counseling/chat/$_activeSessionId/messages'),
        headers: _headers,
        body: jsonEncode({
          'sender_role': 'student',
          'content': text,
        }),
      );
      if (res.statusCode == 200 || res.statusCode == 201) {
        _chatController.clear();
        await _fetchMessages(_activeSessionId!);
      } else {
        _showSnack('Send failed (${res.statusCode}): ${res.body}');
      }
    } catch (e) {
      _showSnack('Network error: $e');
    }
  }

  void _showSnack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Mood & Counseling'),
        backgroundColor: Colors.white,
        foregroundColor: _kInk,
        elevation: 0.5,
        actions: [
          IconButton(
            tooltip: 'Refresh from Backend',
            onPressed: _loadInitialData,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          _sectionCard(
            color: Colors.white,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Daily Mood Check-In',
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: _kInk,
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Private journals stay personal and are not scanned by community crisis NLP.',
                  style: TextStyle(fontSize: 12, color: _kInk),
                ),
                const SizedBox(height: 12),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: List.generate(5, (i) {
                    final int score = i + 1;
                    final bool selected = _selectedMoodScore == score;
                    return ChoiceChip(
                      label: Text('$score'),
                      selected: selected,
                      selectedColor: _kMint,
                      onSelected: (_) =>
                          setState(() => _selectedMoodScore = score),
                    );
                  }),
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: _moodTags.map((tag) {
                    final bool active = _selectedMoodTag == tag;
                    return ChoiceChip(
                      label: Text(tag),
                      selected: active,
                      selectedColor: _kLilac,
                      onSelected: (_) => setState(() => _selectedMoodTag = tag),
                    );
                  }).toList(),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _journalController,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    labelText: 'Private Journal (Optional)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    style: FilledButton.styleFrom(backgroundColor: _kTeal),
                    onPressed: _saveMoodLog,
                    child: const Text('Save Mood Log'),
                  ),
                ),
              ],
            ),
          ),
          _sectionCard(
            color: _isSustainedLowMood ? _kPeach : Colors.white,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Mood Trend',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: _kInk,
                      ),
                    ),
                    _statusPill(
                      _isSustainedLowMood ? 'Sustained Low Mood' : 'Steady',
                      _isSustainedLowMood ? _kButter : _kMint,
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  _trendSummary,
                  style: const TextStyle(fontSize: 12, color: _kInk),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: _moodLogs.map((log) {
                    final tag = (log['mood_tag'] ?? log['tag'] ?? '') as String;
                    final score = log['mood_score'] ?? log['score'] ?? '';
                    final id = log['id'] ?? log['log_id'] ?? '';
                    return _statusPill(
                      '#$id: $score/5 ($tag)',
                      _tagColor(tag),
                    );
                  }).toList(),
                ),
                if (_isSustainedLowMood) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'You have logged low mood across recent check-ins. Would you like to book a session with a campus counselor?',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: _kInk,
                    ),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: () {
                      setState(() {
                        _reasonController.text =
                            'Following up on recent low-mood check-ins.';
                      });
                      _showSnack(
                          'Scroll down to choose a slot and book counseling.');
                    },
                    icon: const Icon(Icons.support_agent),
                    label: const Text('Book Counseling'),
                  ),
                ],
              ],
            ),
          ),
          _sectionCard(
            color: Colors.white,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Counseling Appointment',
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: _kInk,
                  ),
                ),
                const SizedBox(height: 10),
                if (_slots.isEmpty)
                  const Text(
                    'No available slots right now.',
                    style: TextStyle(fontSize: 13, color: _kInk),
                  )
                else
                  DropdownButtonFormField<String>(
                    value: _selectedSlotId,
                    decoration: const InputDecoration(
                      labelText: 'Select Available Slot',
                      border: OutlineInputBorder(),
                    ),
                    items: _slots.map((s) {
                      final id = _slotKey(s);
                      final counselor = s['counselor_name'] ?? 'Counselor';
                      final start = s['start_time'] ?? '';
                      return DropdownMenuItem<String>(
                        value: id,
                        child: Text('$counselor ($start)'),
                      );
                    }).toList(),
                    onChanged: (val) {
                      if (val != null) setState(() => _selectedSlotId = val);
                    },
                  ),
                const SizedBox(height: 12),
                const Text(
                  'Identity Disclosure Mode',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: _kInk,
                  ),
                ),
                RadioListTile<String>(
                  contentPadding: EdgeInsets.zero,
                  title: const Text(
                    'Anonymous (Counselor sees token & mood summary)',
                  ),
                  value: 'anonymous',
                  groupValue: _disclosureMode,
                  onChanged: (val) => setState(() => _disclosureMode = val!),
                ),
                RadioListTile<String>(
                  contentPadding: EdgeInsets.zero,
                  title: const Text(
                    'Identified (Share real name & matric number)',
                  ),
                  value: 'identified',
                  groupValue: _disclosureMode,
                  onChanged: (val) => setState(() => _disclosureMode = val!),
                ),
                TextField(
                  controller: _realNameController,
                  decoration: const InputDecoration(
                    labelText: 'Full Name (Required if identified / disclosing)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _matricNoController,
                  decoration: const InputDecoration(
                    labelText:
                        'Matric Number (Required if identified / disclosing)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _reasonController,
                  decoration: const InputDecoration(
                    labelText: 'Brief Note (Optional)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    style: FilledButton.styleFrom(backgroundColor: _kTeal),
                    onPressed: _submitAppointment,
                    child: const Text('Request Appointment'),
                  ),
                ),
                if (_activeApptId != null) ...[
                  const SizedBox(height: 12),
                  _statusPill(
                    'Appt #$_activeApptId Status: $_appointmentStatus',
                    _kSky,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Shared Mood Summary: $_moodSnapshot',
                    style: const TextStyle(fontSize: 12, color: _kInk),
                  ),
                ],
              ],
            ),
          ),
          _sectionCard(
            color: Colors.white,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      _activeSessionId == null
                          ? 'Secure Chat'
                          : 'Secure Chat (Session #$_activeSessionId)',
                      style: const TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: _kInk,
                      ),
                    ),
                    _statusPill(
                      _isIdentityDisclosedInChat
                          ? 'Identity Disclosed'
                          : 'Anonymous',
                      _isIdentityDisclosedInChat ? _kMint : _kLilac,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                if (_messages.isEmpty)
                  const Text(
                    'No messages yet. Book an appointment and send a message below.',
                    style: TextStyle(fontSize: 12, color: _kInk),
                  )
                else
                  ..._messages.map(
                    (m) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Text(
                        '[${m['sender_role']}] ${m['content']}',
                        style: const TextStyle(fontSize: 13, color: _kInk),
                      ),
                    ),
                  ),
                const SizedBox(height: 8),
                if (!_isIdentityDisclosedInChat)
                  Align(
                    alignment: Alignment.centerLeft,
                    child: OutlinedButton.icon(
                      onPressed: _discloseIdentityInChat,
                      icon: const Icon(Icons.visibility),
                      label: const Text('Disclose My Identity in Chat'),
                    ),
                  ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _chatController,
                        decoration: const InputDecoration(
                          hintText: 'Write a message...',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton.filled(
                      style: IconButton.styleFrom(backgroundColor: _kTeal),
                      onPressed: _sendChatMessage,
                      icon: const Icon(Icons.send),
                    ),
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