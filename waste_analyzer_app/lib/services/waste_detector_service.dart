import 'dart:async';
import 'dart:isolate';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_tflite/flutter_tflite.dart';

import '../models/waste_detection.dart';

/// Loads and runs the TFLite waste detection model.
/// Handles:
///   - Model loading from assets
///   - Camera frame → inference
///   - Gallery image → inference
///   - Throttling (skip frames to maintain UI smoothness)
class WasteDetectorService {
  static const String _modelPath    = 'assets/models/waste_model.tflite';
  static const String _labelsPath   = 'assets/models/labels.txt';
  static const int    _inputSize    = 640;
  static const double _confThreshold = 0.25;
  static const double _iouThreshold  = 0.7;

  bool _isLoaded    = false;
  bool _isRunning   = false;
  int  _frameCount  = 0;
  static const int _skipFrames = 2; // process every 3rd frame for smooth UI

  /// Load model into memory. Call once at app start.
  Future<bool> loadModel() async {
    try {
      final result = await Tflite.loadModel(
        model: _modelPath,
        labels: _labelsPath,
        numThreads: 4,
        isAsset: true,
        useGpuDelegate: true,   // GPU acceleration — falls back to CPU
      );
      _isLoaded = result == 'success';
      debugPrint('[WasteDetector] Model loaded: $_isLoaded');
      return _isLoaded;
    } catch (e) {
      debugPrint('[WasteDetector] Model load failed: $e');
      _isLoaded = false;
      return false;
    }
  }

  void dispose() {
    Tflite.close();
    _isLoaded = false;
  }

  bool get isReady => _isLoaded && !_isRunning;

  /// Run inference on a live camera frame.
  /// Returns null if model is busy or frame should be skipped.
  Future<FrameResult?> detectFromCameraFrame(CameraImage frame) async {
    _frameCount++;
    if (_frameCount % (_skipFrames + 1) != 0) return null;
    if (!isReady) return null;

    _isRunning = true;
    final stopwatch = Stopwatch()..start();

    try {
      final results = await Tflite.detectObjectOnFrame(
        bytesList: frame.planes.map((p) => p.bytes).toList(),
        model: 'YOLO',
        imageHeight: frame.height,
        imageWidth:  frame.width,
        imageMean:   0.0,
        imageStd:    255.0,
        numResultsPerClass: 5,
        threshold: _confThreshold,
      );

      stopwatch.stop();
      return _parseResults(results, stopwatch.elapsedMilliseconds);
    } catch (e) {
      debugPrint('[WasteDetector] Inference error: $e');
      return null;
    } finally {
      _isRunning = false;
    }
  }

  /// Run inference on a still image (Uint8List, any format).
  Future<FrameResult?> detectFromImageBytes(Uint8List imageBytes) async {
    if (!_isLoaded) return null;

    _isRunning = true;
    final stopwatch = Stopwatch()..start();

    try {
      final results = await Tflite.detectObjectOnImage(
        path: '',
        model: 'YOLO',
        threshold: _confThreshold,
        numResultsPerClass: 10,
        imageMean: 0.0,
        imageStd: 255.0,
        asynch: true,
      );

      stopwatch.stop();
      return _parseResults(results, stopwatch.elapsedMilliseconds);
    } catch (e) {
      debugPrint('[WasteDetector] Image inference error: $e');
      return null;
    } finally {
      _isRunning = false;
    }
  }

  /// Parse raw TFLite output into typed WasteDetection list.
  FrameResult _parseResults(List<dynamic>? raw, int inferenceMs) {
    if (raw == null || raw.isEmpty) {
      return FrameResult(
        detections: [],
        inferenceMs: inferenceMs,
        timestamp: DateTime.now(),
      );
    }

    final detections = <WasteDetection>[];

    for (final item in raw) {
      try {
        final classIndex = (item['detectedClass'] as int?) ?? 6;
        final confidence = (item['confidenceInClass'] as double?) ?? 0.0;

        if (confidence < _confThreshold) continue;

        // Bounding box from TFLite is normalized [0,1]
        final rect = item['rect'] as Map<dynamic, dynamic>?;
        if (rect == null) continue;

        final x = (rect['x'] as double?) ?? 0.0;
        final y = (rect['y'] as double?) ?? 0.0;
        final w = (rect['w'] as double?) ?? 0.0;
        final h = (rect['h'] as double?) ?? 0.0;

        detections.add(WasteDetection(
          wasteClass:  WasteClassExtension.fromIndex(classIndex),
          confidence:  confidence,
          boundingBox: ui.Rect.fromLTWH(x, y, w, h),
        ));
      } catch (e) {
        debugPrint('[WasteDetector] Parse error for item: $e');
      }
    }

    // Sort by confidence descending
    detections.sort((a, b) => b.confidence.compareTo(a.confidence));

    return FrameResult(
      detections: detections,
      inferenceMs: inferenceMs,
      timestamp: DateTime.now(),
    );
  }
}
