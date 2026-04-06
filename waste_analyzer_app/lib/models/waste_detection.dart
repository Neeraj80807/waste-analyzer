import 'dart:ui';

// ─── Waste class definitions ───────────────────────────────────────────────
enum WasteClass {
  organic,
  plastic,
  metal,
  glass,
  paper,
  hazardous,
  general,
}

extension WasteClassExtension on WasteClass {
  String get label {
    switch (this) {
      case WasteClass.organic:   return 'Organic';
      case WasteClass.plastic:   return 'Plastic';
      case WasteClass.metal:     return 'Metal';
      case WasteClass.glass:     return 'Glass';
      case WasteClass.paper:     return 'Paper';
      case WasteClass.hazardous: return 'Hazardous';
      case WasteClass.general:   return 'General';
    }
  }

  Color get color {
    switch (this) {
      case WasteClass.organic:   return const Color(0xFF4CAF50); // Green
      case WasteClass.plastic:   return const Color(0xFFFFC107); // Yellow
      case WasteClass.metal:     return const Color(0xFF9E9E9E); // Gray
      case WasteClass.glass:     return const Color(0xFF00BCD4); // Teal
      case WasteClass.paper:     return const Color(0xFF2196F3); // Blue
      case WasteClass.hazardous: return const Color(0xFFF44336); // Red
      case WasteClass.general:   return const Color(0xFF212121); // Black
    }
  }

  String get emoji {
    switch (this) {
      case WasteClass.organic:   return '🥦';
      case WasteClass.plastic:   return '🧴';
      case WasteClass.metal:     return '🥫';
      case WasteClass.glass:     return '🫙';
      case WasteClass.paper:     return '📄';
      case WasteClass.hazardous: return '☢️';
      case WasteClass.general:   return '🗑️';
    }
  }

  String get binInstruction {
    switch (this) {
      case WasteClass.organic:
        return 'Green bin — compost / wet waste';
      case WasteClass.plastic:
        return 'Yellow bin — dry recyclable plastic';
      case WasteClass.metal:
        return 'Gray bin — metal recycling';
      case WasteClass.glass:
        return 'Teal bin — glass recycling';
      case WasteClass.paper:
        return 'Blue bin — paper / cardboard';
      case WasteClass.hazardous:
        return 'Red bin — hazardous / e-waste collection point';
      case WasteClass.general:
        return 'Black bin — non-recyclable residual waste';
    }
  }

  static WasteClass fromIndex(int index) {
    if (index < 0 || index >= WasteClass.values.length) {
      return WasteClass.general;
    }
    return WasteClass.values[index];
  }
}

// ─── Single detection result ───────────────────────────────────────────────
class WasteDetection {
  final WasteClass wasteClass;
  final double confidence;
  final Rect boundingBox;    // normalized (0.0–1.0)
  final List<Offset>? mask;  // normalized polygon points (if segmentation)

  const WasteDetection({
    required this.wasteClass,
    required this.confidence,
    required this.boundingBox,
    this.mask,
  });

  @override
  String toString() =>
      '${wasteClass.label} (${(confidence * 100).toStringAsFixed(0)}%)';
}

// ─── Inference frame result ────────────────────────────────────────────────
class FrameResult {
  final List<WasteDetection> detections;
  final int inferenceMs;
  final DateTime timestamp;

  const FrameResult({
    required this.detections,
    required this.inferenceMs,
    required this.timestamp,
  });

  bool get hasDetections => detections.isNotEmpty;

  Map<WasteClass, int> get classCounts {
    final counts = <WasteClass, int>{};
    for (final d in detections) {
      counts[d.wasteClass] = (counts[d.wasteClass] ?? 0) + 1;
    }
    return counts;
  }

  List<WasteClass> get detectedClasses =>
      classCounts.keys.toList()..sort((a, b) => a.index.compareTo(b.index));
}
