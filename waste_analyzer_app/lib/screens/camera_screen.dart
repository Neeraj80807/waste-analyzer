import 'dart:io';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:permission_handler/permission_handler.dart';

import '../models/waste_detection.dart';
import '../services/waste_detector_service.dart';
import '../widgets/detection_overlay.dart';
import 'results_screen.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({super.key});

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen>
    with WidgetsBindingObserver {

  CameraController? _controller;
  List<CameraDescription> _cameras = [];
  final WasteDetectorService _detector = WasteDetectorService();

  FrameResult? _currentResult;
  bool _isModelReady = false;
  bool _isProcessing = false;
  bool _showLegend   = true;

  // Stats
  int _totalFrames  = 0;
  double _avgFps    = 0;
  DateTime? _lastFrameTime;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _initCamera();
    _loadModel();
  }

  Future<void> _loadModel() async {
    final ok = await _detector.loadModel();
    if (mounted) setState(() => _isModelReady = ok);

    if (!ok) {
      _showSnack('Model not found. Place waste_model.tflite in assets/models/',
          error: true);
    }
  }

  Future<void> _initCamera() async {
    final status = await Permission.camera.request();
    if (status.isDenied) {
      _showSnack('Camera permission required', error: true);
      return;
    }

    _cameras = await availableCameras();
    if (_cameras.isEmpty) {
      _showSnack('No camera found', error: true);
      return;
    }

    await _startCamera(_cameras.first);
  }

  Future<void> _startCamera(CameraDescription camera) async {
    _controller?.dispose();

    final controller = CameraController(
      camera,
      ResolutionPreset.high,      // 1280x720 — good balance for inference
      enableAudio: false,
      imageFormatGroup: Platform.isAndroid
          ? ImageFormatGroup.yuv420   // fastest for Android TFLite
          : ImageFormatGroup.bgra8888, // fastest for iOS
    );

    try {
      await controller.initialize();
      _controller = controller;

      await controller.startImageStream(_onCameraFrame);

      if (mounted) setState(() {});
    } catch (e) {
      debugPrint('[Camera] Init error: $e');
      _showSnack('Camera init failed: $e', error: true);
    }
  }

  void _onCameraFrame(CameraImage frame) async {
    if (!_isModelReady || _isProcessing) return;

    _isProcessing = true;

    final result = await _detector.detectFromCameraFrame(frame);

    if (result != null && mounted) {
      // FPS calculation
      final now = DateTime.now();
      if (_lastFrameTime != null) {
        final deltaMs = now.difference(_lastFrameTime!).inMilliseconds;
        _avgFps = 0.8 * _avgFps + 0.2 * (1000 / deltaMs.clamp(1, 999));
      }
      _lastFrameTime = now;
      _totalFrames++;

      setState(() => _currentResult = result);
    }

    _isProcessing = false;
  }

  // ── Capture current frame for detailed analysis ──────────────────────────
  Future<void> _captureAndAnalyze() async {
    if (_controller == null || !_controller!.value.isInitialized) return;

    await _controller!.stopImageStream();

    try {
      final file = await _controller!.takePicture();
      final bytes = await File(file.path).readAsBytes();

      if (!mounted) return;

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(
            imageBytes: bytes,
            result: _currentResult,
          ),
        ),
      ).then((_) => _controller?.startImageStream(_onCameraFrame));
    } catch (e) {
      _showSnack('Capture failed: $e', error: true);
      _controller?.startImageStream(_onCameraFrame);
    }
  }

  // ── Load image from gallery ───────────────────────────────────────────────
  Future<void> _pickFromGallery() async {
    await _controller?.stopImageStream();

    try {
      final picker = ImagePicker();
      final xFile = await picker.pickImage(source: ImageSource.gallery);
      if (xFile == null) {
        _controller?.startImageStream(_onCameraFrame);
        return;
      }

      final bytes = await File(xFile.path).readAsBytes();
      final result = await _detector.detectFromImageBytes(bytes);

      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(imageBytes: bytes, result: result),
        ),
      ).then((_) => _controller?.startImageStream(_onCameraFrame));
    } catch (e) {
      _showSnack('Gallery error: $e', error: true);
      _controller?.startImageStream(_onCameraFrame);
    }
  }

  // ── Switch front/back camera ──────────────────────────────────────────────
  Future<void> _flipCamera() async {
    if (_cameras.length < 2) return;
    final current = _controller?.description;
    final next = _cameras.firstWhere(
      (c) => c.lensDirection != current?.lensDirection,
      orElse: () => _cameras.first,
    );
    await _startCamera(next);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (_controller == null || !_controller!.value.isInitialized) return;
    if (state == AppLifecycleState.inactive) {
      _controller?.stopImageStream();
      _controller?.dispose();
    } else if (state == AppLifecycleState.resumed) {
      _initCamera();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller?.dispose();
    _detector.dispose();
    super.dispose();
  }

  // ─── BUILD ───────────────────────────────────────────────────────────────
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        child: Column(
          children: [
            _buildTopBar(),
            Expanded(child: _buildCameraPreview()),
            if (_showLegend)
              WasteLegendPanel(
                activeClasses: _currentResult?.detectedClasses.toSet() ?? {},
              ),
            _buildBottomControls(),
          ],
        ),
      ),
    );
  }

  Widget _buildTopBar() {
    return Container(
      color: Colors.black,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        children: [
          const Icon(Icons.recycling, color: Color(0xFF4CAF50), size: 22),
          const SizedBox(width: 8),
          const Text('Waste Analyzer',
              style: TextStyle(color: Colors.white,
                  fontSize: 16, fontWeight: FontWeight.bold)),
          const Spacer(),
          // Model status indicator
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color: _isModelReady
                  ? const Color(0xFF4CAF50).withOpacity(0.2)
                  : Colors.red.withOpacity(0.2),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: _isModelReady ? const Color(0xFF4CAF50) : Colors.red,
                width: 1,
              ),
            ),
            child: Text(
              _isModelReady ? 'AI Ready' : 'No Model',
              style: TextStyle(
                color: _isModelReady ? const Color(0xFF4CAF50) : Colors.red,
                fontSize: 11,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          const SizedBox(width: 8),
          // FPS counter
          if (_isModelReady && _totalFrames > 0)
            Text('${_avgFps.toStringAsFixed(0)} fps',
                style: const TextStyle(color: Colors.white54, fontSize: 11)),
          const SizedBox(width: 8),
          // Inference time
          if (_currentResult != null)
            Text('${_currentResult!.inferenceMs}ms',
                style: const TextStyle(color: Colors.white54, fontSize: 11)),
        ],
      ),
    );
  }

  Widget _buildCameraPreview() {
    if (_controller == null || !_controller!.value.isInitialized) {
      return const Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircularProgressIndicator(color: Color(0xFF4CAF50)),
            SizedBox(height: 12),
            Text('Starting camera...', style: TextStyle(color: Colors.white60)),
          ],
        ),
      );
    }

    return LayoutBuilder(
      builder: (context, constraints) {
        return Stack(
          alignment: Alignment.center,
          children: [
            // Camera feed (fill container)
            SizedBox.expand(
              child: FittedBox(
                fit: BoxFit.cover,
                child: SizedBox(
                  width:  _controller!.value.previewSize!.height,
                  height: _controller!.value.previewSize!.width,
                  child: CameraPreview(_controller!),
                ),
              ),
            ),

            // Detection overlay
            DetectionOverlay(
              result: _currentResult,
              previewSize: Size(constraints.maxWidth, constraints.maxHeight),
            ),

            // No detections hint
            if (_isModelReady && _currentResult != null
                && !_currentResult!.hasDetections)
              Positioned(
                top: 16,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.black54,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: const Text('Point camera at waste area',
                      style: TextStyle(color: Colors.white70, fontSize: 12)),
                ),
              ),

            // Detection count badge
            if (_currentResult != null && _currentResult!.hasDetections)
              Positioned(
                top: 16,
                right: 16,
                child: _DetectionBadge(count: _currentResult!.detections.length),
              ),

            // Crosshair / viewfinder frame
            _buildViewfinderFrame(),
          ],
        );
      },
    );
  }

  Widget _buildViewfinderFrame() {
    return IgnorePointer(
      child: Container(
        margin: const EdgeInsets.all(40),
        decoration: BoxDecoration(
          border: Border.all(color: Colors.white24, width: 1),
          borderRadius: BorderRadius.circular(8),
        ),
      ),
    );
  }

  Widget _buildBottomControls() {
    return Container(
      color: Colors.black,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: [
          // Gallery picker
          _ControlButton(
            icon: Icons.photo_library_outlined,
            label: 'Gallery',
            onTap: _pickFromGallery,
          ),

          // Main capture button
          GestureDetector(
            onTap: _captureAndAnalyze,
            child: Container(
              width: 72,
              height: 72,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white, width: 3),
                color: _isModelReady
                    ? const Color(0xFF4CAF50)
                    : Colors.grey,
              ),
              child: const Icon(Icons.camera_alt,
                  color: Colors.white, size: 32),
            ),
          ),

          // Flip camera
          _ControlButton(
            icon: Icons.flip_camera_android_outlined,
            label: 'Flip',
            onTap: _flipCamera,
          ),
        ],
      ),
    );
  }

  void _showSnack(String msg, {bool error = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: error ? Colors.red.shade700 : Colors.green.shade700,
    ));
  }
}

// ─── Helper widgets ───────────────────────────────────────────────────────────
class _ControlButton extends StatelessWidget {
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  const _ControlButton({
    required this.icon,
    required this.label,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: Colors.white, size: 28),
          const SizedBox(height: 4),
          Text(label,
              style: const TextStyle(color: Colors.white60, fontSize: 11)),
        ],
      ),
    );
  }
}

class _DetectionBadge extends StatelessWidget {
  final int count;
  const _DetectionBadge({required this.count});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: const Color(0xFF4CAF50),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text('$count item${count > 1 ? "s" : ""}',
          style: const TextStyle(
              color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold)),
    );
  }
}
