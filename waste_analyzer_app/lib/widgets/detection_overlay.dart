import 'package:flutter/material.dart';
import '../models/waste_detection.dart';

/// Transparent overlay that draws colored bounding boxes + labels
/// on top of the live camera preview.
///
/// Usage:
///   Stack(
///     children: [
///       CameraPreview(controller),
///       DetectionOverlay(result: _frameResult, previewSize: previewSize),
///     ],
///   )
class DetectionOverlay extends StatelessWidget {
  final FrameResult? result;
  final Size previewSize;

  const DetectionOverlay({
    super.key,
    required this.result,
    required this.previewSize,
  });

  @override
  Widget build(BuildContext context) {
    if (result == null || !result!.hasDetections) {
      return const SizedBox.expand();
    }
    return CustomPaint(
      size: previewSize,
      painter: _DetectionPainter(result: result!, previewSize: previewSize),
    );
  }
}

class _DetectionPainter extends CustomPainter {
  final FrameResult result;
  final Size previewSize;

  _DetectionPainter({required this.result, required this.previewSize});

  @override
  void paint(Canvas canvas, Size size) {
    for (final detection in result.detections) {
      _drawDetection(canvas, size, detection);
    }
  }

  void _drawDetection(Canvas canvas, Size size, WasteDetection detection) {
    final color = detection.wasteClass.color;
    final rect  = _scaleRect(detection.boundingBox, size);

    // ── Semi-transparent fill ────────────────────────────────────────────
    final fillPaint = Paint()
      ..color  = color.withOpacity(0.25)
      ..style  = PaintingStyle.fill;
    canvas.drawRect(rect, fillPaint);

    // ── Solid border ─────────────────────────────────────────────────────
    final borderPaint = Paint()
      ..color       = color
      ..style       = PaintingStyle.stroke
      ..strokeWidth = 2.5;
    canvas.drawRect(rect, borderPaint);

    // ── Corner accents (makes it look like a HUD) ─────────────────────
    _drawCornerAccents(canvas, rect, color);

    // ── Label background + text ───────────────────────────────────────
    _drawLabel(canvas, rect, detection);
  }

  /// Draw short corner lines for a HUD-style detection box.
  void _drawCornerAccents(Canvas canvas, Rect rect, Color color) {
    final paint = Paint()
      ..color       = color
      ..style       = PaintingStyle.stroke
      ..strokeWidth = 3.5
      ..strokeCap   = StrokeCap.square;

    const len = 14.0;

    // Top-left
    canvas.drawLine(rect.topLeft, rect.topLeft + const Offset(len, 0), paint);
    canvas.drawLine(rect.topLeft, rect.topLeft + const Offset(0, len), paint);
    // Top-right
    canvas.drawLine(rect.topRight, rect.topRight - const Offset(len, 0), paint);
    canvas.drawLine(rect.topRight, rect.topRight + const Offset(0, len), paint);
    // Bottom-left
    canvas.drawLine(rect.bottomLeft, rect.bottomLeft + const Offset(len, 0), paint);
    canvas.drawLine(rect.bottomLeft, rect.bottomLeft - const Offset(0, len), paint);
    // Bottom-right
    canvas.drawLine(rect.bottomRight, rect.bottomRight - const Offset(len, 0), paint);
    canvas.drawLine(rect.bottomRight, rect.bottomRight - const Offset(0, len), paint);
  }

  void _drawLabel(Canvas canvas, Rect rect, WasteDetection detection) {
    final color = detection.wasteClass.color;
    final label = '${detection.wasteClass.label} '
        '${(detection.confidence * 100).toStringAsFixed(0)}%';

    final tp = TextPainter(
      text: TextSpan(
        text: label,
        style: TextStyle(
          color: _labelTextColor(color),
          fontSize: 12.5,
          fontWeight: FontWeight.bold,
          letterSpacing: 0.5,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();

    const padding = EdgeInsets.symmetric(horizontal: 6, vertical: 3);
    final labelW = tp.width  + padding.horizontal;
    final labelH = tp.height + padding.vertical;

    // Position: above the box if there's space, inside top otherwise
    final labelTop = rect.top - labelH > 0
        ? rect.top - labelH
        : rect.top;
    final labelRect = Rect.fromLTWH(rect.left, labelTop, labelW, labelH);

    // Background
    canvas.drawRRect(
      RRect.fromRectAndRadius(labelRect, const Radius.circular(3)),
      Paint()..color = color,
    );

    // Text
    tp.paint(canvas, Offset(
      labelRect.left + padding.left,
      labelRect.top  + padding.top,
    ));
  }

  Color _labelTextColor(Color bg) {
    // Use black text on yellow (plastic), white text on others
    final luminance = bg.computeLuminance();
    return luminance > 0.35 ? Colors.black87 : Colors.white;
  }

  Rect _scaleRect(Rect normalized, Size canvasSize) {
    return Rect.fromLTWH(
      normalized.left   * canvasSize.width,
      normalized.top    * canvasSize.height,
      normalized.width  * canvasSize.width,
      normalized.height * canvasSize.height,
    );
  }

  @override
  bool shouldRepaint(_DetectionPainter oldDelegate) =>
      oldDelegate.result != result;
}

// ─── Legend Panel ─────────────────────────────────────────────────────────
/// Shows the 7 waste class colors in a bottom panel.
/// Active classes (currently detected) glow; inactive ones are dimmed.
class WasteLegendPanel extends StatelessWidget {
  final Set<WasteClass> activeClasses;

  const WasteLegendPanel({super.key, required this.activeClasses});

  @override
  Widget build(BuildContext context) {
    return Container(
      color: Colors.black.withOpacity(0.75),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: WasteClass.values
            .map((cls) => _LegendChip(
                  wasteClass: cls,
                  isActive: activeClasses.contains(cls),
                ))
            .toList(),
      ),
    );
  }
}

class _LegendChip extends StatelessWidget {
  final WasteClass wasteClass;
  final bool isActive;

  const _LegendChip({required this.wasteClass, required this.isActive});

  @override
  Widget build(BuildContext context) {
    final color = isActive
        ? wasteClass.color
        : wasteClass.color.withOpacity(0.3);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          width:  isActive ? 18 : 14,
          height: isActive ? 18 : 14,
          decoration: BoxDecoration(
            color: color,
            shape: BoxShape.circle,
            boxShadow: isActive
                ? [BoxShadow(color: color.withOpacity(0.6), blurRadius: 8)]
                : [],
          ),
        ),
        const SizedBox(height: 3),
        Text(
          wasteClass.label,
          style: TextStyle(
            color: isActive ? Colors.white : Colors.white38,
            fontSize: 8.5,
            fontWeight: isActive ? FontWeight.bold : FontWeight.normal,
          ),
        ),
      ],
    );
  }
}
