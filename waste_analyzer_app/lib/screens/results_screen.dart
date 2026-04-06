import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:gallery_saver/gallery_saver.dart';
import 'package:path_provider/path_provider.dart';

import '../models/waste_detection.dart';

/// Shown after capturing a frame.
/// Displays:
///   - Captured image
///   - Per-class detection breakdown
///   - Bin instructions for each detected waste type
///   - Save to gallery button
class ResultsScreen extends StatelessWidget {
  final Uint8List imageBytes;
  final FrameResult? result;

  const ResultsScreen({
    super.key,
    required this.imageBytes,
    required this.result,
  });

  @override
  Widget build(BuildContext context) {
    final detections = result?.detections ?? [];
    final classCounts = result?.classCounts ?? {};

    return Scaffold(
      backgroundColor: const Color(0xFF121212),
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: const Text('Scan Result',
            style: TextStyle(fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            icon: const Icon(Icons.save_alt_outlined),
            tooltip: 'Save to gallery',
            onPressed: () => _saveToGallery(context),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ── Captured image ───────────────────────────────────────────
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: Image.memory(imageBytes,
                  width: double.infinity, fit: BoxFit.cover),
            ),
            const SizedBox(height: 16),

            // ── Stats bar ────────────────────────────────────────────────
            _StatsBar(result: result),
            const SizedBox(height: 16),

            if (detections.isEmpty)
              _EmptyState()
            else ...[
              // ── Class breakdown ────────────────────────────────────────
              const Text('Detected Waste Types',
                  style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              _ClassBreakdown(classCounts: classCounts, total: detections.length),
              const SizedBox(height: 20),

              // ── Bin instructions ───────────────────────────────────────
              const Text('Segregation Guide',
                  style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              ...classCounts.keys.map((cls) => _BinCard(wasteClass: cls)),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _saveToGallery(BuildContext context) async {
    try {
      final tmp = await getTemporaryDirectory();
      final file = File('${tmp.path}/waste_scan_${DateTime.now().millisecondsSinceEpoch}.jpg');
      await file.writeAsBytes(imageBytes);
      await GallerySaver.saveImage(file.path, albumName: 'Waste Analyzer');
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Saved to gallery'),
              backgroundColor: Color(0xFF4CAF50)),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Save failed: $e'),
              backgroundColor: Colors.red),
        );
      }
    }
  }
}

class _StatsBar extends StatelessWidget {
  final FrameResult? result;
  const _StatsBar({required this.result});

  @override
  Widget build(BuildContext context) {
    if (result == null) return const SizedBox.shrink();
    return Row(
      children: [
        _StatChip(
          icon: Icons.search,
          label: '${result!.detections.length} items detected',
          color: const Color(0xFF4CAF50),
        ),
        const SizedBox(width: 8),
        _StatChip(
          icon: Icons.timer_outlined,
          label: '${result!.inferenceMs}ms',
          color: const Color(0xFF2196F3),
        ),
        const SizedBox(width: 8),
        _StatChip(
          icon: Icons.category_outlined,
          label: '${result!.detectedClasses.length} types',
          color: const Color(0xFFFFC107),
        ),
      ],
    );
  }
}

class _StatChip extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  const _StatChip({required this.icon, required this.label, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: color.withOpacity(0.15),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.4)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: color, size: 14),
          const SizedBox(width: 4),
          Text(label,
              style: TextStyle(color: color, fontSize: 11,
                  fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}

class _ClassBreakdown extends StatelessWidget {
  final Map<WasteClass, int> classCounts;
  final int total;
  const _ClassBreakdown({required this.classCounts, required this.total});

  @override
  Widget build(BuildContext context) {
    final sorted = classCounts.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));

    return Column(
      children: sorted.map((e) {
        final pct = total > 0 ? e.value / total : 0.0;
        return Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Row(
            children: [
              Container(
                width: 16, height: 16,
                decoration: BoxDecoration(
                  color: e.key.color, shape: BoxShape.circle),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 3,
                child: Text(e.key.label,
                    style: const TextStyle(color: Colors.white, fontSize: 13)),
              ),
              Expanded(
                flex: 5,
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(4),
                  child: LinearProgressIndicator(
                    value: pct,
                    backgroundColor: Colors.white12,
                    valueColor: AlwaysStoppedAnimation(e.key.color),
                    minHeight: 8,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Text('${e.value}',
                  style: const TextStyle(color: Colors.white60, fontSize: 12)),
            ],
          ),
        );
      }).toList(),
    );
  }
}

class _BinCard extends StatelessWidget {
  final WasteClass wasteClass;
  const _BinCard({required this.wasteClass});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: wasteClass.color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: wasteClass.color.withOpacity(0.4)),
      ),
      child: Row(
        children: [
          Text(wasteClass.emoji, style: const TextStyle(fontSize: 28)),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(wasteClass.label,
                    style: TextStyle(
                        color: wasteClass.color,
                        fontWeight: FontWeight.bold,
                        fontSize: 14)),
                const SizedBox(height: 2),
                Text(wasteClass.binInstruction,
                    style: const TextStyle(
                        color: Colors.white70, fontSize: 12)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyState extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        children: const [
          SizedBox(height: 40),
          Icon(Icons.search_off, color: Colors.white30, size: 60),
          SizedBox(height: 12),
          Text('No waste detected in this frame',
              style: TextStyle(color: Colors.white54, fontSize: 14)),
          SizedBox(height: 6),
          Text('Try capturing a closer shot of the waste area',
              style: TextStyle(color: Colors.white30, fontSize: 12)),
        ],
      ),
    );
  }
}
