const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, PageBreak, LevelFormat,
  ExternalHyperlink, TableOfContents
} = require("docx");
const fs = require("fs");

// ─── Color palette ────────────────────────────────────────────────────────────
const COLORS = {
  primary:    "1B5E20",   // deep green
  secondary:  "2E7D32",   // mid green
  accent:     "43A047",   // light green
  headerBg:   "1B5E20",
  rowAlt:     "F1F8E9",
  rowHead:    "C8E6C9",
  border:     "A5D6A7",
  white:      "FFFFFF",
  dark:       "212121",
  gray:       "616161",
  lightGray:  "F5F5F5",
};

// ─── Helpers ──────────────────────────────────────────────────────────────────
const border = (color = COLORS.border) => ({
  style: BorderStyle.SINGLE, size: 1, color
});
const cellBorders = (color = COLORS.border) => ({
  top: border(color), bottom: border(color),
  left: border(color), right: border(color),
});
const cellMargins = { top: 100, bottom: 100, left: 140, right: 140 };

function hCell(text, bgColor = COLORS.headerBg, width = 1800) {
  return new TableCell({
    borders: cellBorders(COLORS.border),
    width: { size: width, type: WidthType.DXA },
    shading: { fill: bgColor, type: ShadingType.CLEAR },
    margins: cellMargins,
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text, bold: true, color: COLORS.white, size: 20, font: "Arial" })]
    })]
  });
}

function dCell(text, bgColor = COLORS.white, width = 1800, bold = false, color = COLORS.dark) {
  return new TableCell({
    borders: cellBorders(COLORS.border),
    width: { size: width, type: WidthType.DXA },
    shading: { fill: bgColor, type: ShadingType.CLEAR },
    margins: cellMargins,
    children: [new Paragraph({
      children: [new TextRun({ text, bold, color, size: 18, font: "Arial" })]
    })]
  });
}

function heading1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 200 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: COLORS.accent, space: 1 } },
    children: [new TextRun({ text, bold: true, color: COLORS.primary, size: 36, font: "Arial" })]
  });
}

function heading2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 280, after: 140 },
    children: [new TextRun({ text, bold: true, color: COLORS.secondary, size: 28, font: "Arial" })]
  });
}

function heading3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 220, after: 100 },
    children: [new TextRun({ text, bold: true, color: COLORS.accent, size: 24, font: "Arial" })]
  });
}

function body(text, italic = false, color = COLORS.dark) {
  return new Paragraph({
    spacing: { before: 80, after: 80 },
    children: [new TextRun({ text, italic, color, size: 20, font: "Arial" })]
  });
}

function bullet(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "bullets", level },
    spacing: { before: 60, after: 60 },
    children: [new TextRun({ text, size: 20, font: "Arial", color: COLORS.dark })]
  });
}

function note(text) {
  return new Paragraph({
    spacing: { before: 100, after: 100 },
    shading: { fill: COLORS.rowAlt, type: ShadingType.CLEAR },
    indent: { left: 360 },
    border: { left: { style: BorderStyle.SINGLE, size: 12, color: COLORS.accent, space: 2 } },
    children: [new TextRun({ text, italic: true, size: 18, font: "Arial", color: COLORS.gray })]
  });
}

function spacer(lines = 1) {
  return Array.from({ length: lines }, () =>
    new Paragraph({ spacing: { before: 80, after: 80 }, children: [new TextRun("")] })
  );
}

// ─── WASTE COLOR TABLE ────────────────────────────────────────────────────────
const colorTableColWidths = [1800, 1500, 1500, 1800, 1800, 1500];
const colorTableTotal = colorTableColWidths.reduce((a, b) => a + b, 0); // 9900

const wasteColorRows = [
  ["Organic / Vegetable", "Green #4CAF50", "Brown (EU)", "Green (Americas/India)", "Green", "Most intuitive; aligns with nature"],
  ["Plastic",             "Yellow #FFC107","Yellow (EU)","Blue (co-mingled US)",   "Yellow","EU packaging stream; widely recognized"],
  ["Metal",               "Gray #9E9E9E",  "Yellow (EU packaging)", "Gray (UK standalone)", "Gray/Silver", "Metal visual association; differentiates from plastic"],
  ["Glass",               "Teal #00BCD4",  "Green (EU standalone)", "Blue (US co-mingled)",  "Teal",  "Green taken by organic; teal = distinct, emerging digital standard"],
  ["Paper / Cardboard",   "Blue #2196F3",  "Blue",      "Blue",                    "Blue",  "Globally dominant across all regions"],
  ["Hazardous",           "Red #F44336",   "Red",       "Red",                     "Red",   "Universal — WHO, all regional standards"],
  ["E-waste",             "Purple #9C27B0","Purple (EU emerging)", "White/Orange (US/SEA)", "Purple", "Emerging EU convention; no strong global consensus yet"],
  ["General / Mixed",     "Black #212121", "Gray/Black","Gray/Black",              "Black", "Globally consistent residual waste color"],
];

function makeColorTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Waste Type",      COLORS.headerBg, 1800),
      hCell("App Color (Hex)", COLORS.headerBg, 1500),
      hCell("EU Standard",     COLORS.headerBg, 1500),
      hCell("USA / India",     COLORS.headerBg, 1800),
      hCell("Our Choice",      COLORS.headerBg, 1800),
      hCell("Rationale",       COLORS.headerBg, 1500),
    ],
  });

  const dataRows = wasteColorRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, colorTableColWidths[ci],
              ci === 0 || ci === 4, ci === 0 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: colorTableTotal, type: WidthType.DXA },
    columnWidths: colorTableColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── AI MODELS TABLE ──────────────────────────────────────────────────────────
const modelColWidths = [1800, 1800, 1500, 1500, 2700];
const modelTotal = modelColWidths.reduce((a, b) => a + b, 0); // 9300

const modelRows = [
  ["YOLOv8",  "~85.3% mAP", "Very Fast", "Android + iOS", "Current production favorite; best balance speed/accuracy"],
  ["YOLOv11", "~57-86% mAP","Fastest",   "Android + iOS", "22% fewer params than v8; 13.5ms; RECOMMENDED for mobile"],
  ["YOLOv12", "73-86.2%",   "Sub-9ms",   "Android + iOS", "Latest attention-based; 99.2% on plastic sorting tasks"],
  ["YOLOv9",  "~83.5% mAP", "Fast",      "Android + iOS", "High accuracy benchmark; less mobile adoption"],
  ["EfficientDet","~80.4%", "Moderate",  "Android + iOS", "Good accuracy but slower; EfficientDet0/1 for constrained"],
  ["FastSAM", "Segmentation","Very Fast", "Android + iOS", "Real-time segmentation; YOLOv8-seg backbone; 50x faster than SAM"],
  ["SAM (Meta)","Zero-shot", "Slow",      "Server-side",   "Zero-shot generalization; best for offline labeling assistance"],
  ["MobileNet-SSD","99.13%","Fast",       "Embedded/Edge", "Excellent for Raspberry Pi and low-power embedded boards"],
];

function makeModelTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Model",      COLORS.headerBg, 1800),
      hCell("Accuracy",   COLORS.headerBg, 1800),
      hCell("Speed",      COLORS.headerBg, 1500),
      hCell("Platform",   COLORS.headerBg, 1500),
      hCell("Notes",      COLORS.headerBg, 2700),
    ],
  });

  const dataRows = modelRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, modelColWidths[ci],
              ci === 0, ci === 0 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: modelTotal, type: WidthType.DXA },
    columnWidths: modelColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── DATASETS TABLE ───────────────────────────────────────────────────────────
const dsColWidths = [1800, 1000, 1400, 1200, 3900];
const dsTotal = dsColWidths.reduce((a, b) => a + b, 0); // 9300

const datasetRows = [
  ["TACO",           "~1,500", "Instance Seg", "60 / 28",  "Real-world litter; COCO format; best benchmark dataset"],
  ["TrashNet",       "2,527",  "Classification","6",        "Oldest baseline; studio images; good for initial CNN experiments"],
  ["TrashBox",       "17,785", "Cls + Detection","7",       "Includes e-waste; glass, plastic, metal, cardboard, paper, medical"],
  ["RealWaste",      "4,752",  "Classification","9",        "Real-world (no white BG); includes food organics and textile"],
  ["DetectWaste",    "28,000+","Bounding Box",  "Unified",  "Merged multi-source; best for robust multi-dataset training"],
  ["Open Litter Map","100,000+","Multi-label",  "187 sub",  "Largest; community-sourced; 11 main / 187 sub-categories"],
  ["ZeroWaste",      "4,503",  "Instance Seg",  "4",        "High-quality segmentation masks for 4 material types"],
  ["UAVVaste",       "772",    "Seg + Detection","1",       "Drone-based litter dataset; useful for robot aerial view"],
];

function makeDatasetTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Dataset",    COLORS.headerBg, 1800),
      hCell("Images",     COLORS.headerBg, 1000),
      hCell("Annotation", COLORS.headerBg, 1400),
      hCell("Classes",    COLORS.headerBg, 1200),
      hCell("Notes",      COLORS.headerBg, 3900),
    ],
  });

  const dataRows = datasetRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, dsColWidths[ci],
              ci === 0, ci === 0 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: dsTotal, type: WidthType.DXA },
    columnWidths: dsColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── MOBILE FRAMEWORKS TABLE ──────────────────────────────────────────────────
const fwColWidths = [1800, 1600, 1600, 1600, 2700];
const fwTotal = fwColWidths.reduce((a, b) => a + b, 0);

const fwRows = [
  ["TFLite / LiteRT",    "Android (primary)", "Fastest on Android","INT8/FP16/Dynamic", "Best Android choice; GPU delegate; YOLOv11 native export"],
  ["Core ML",            "iOS / macOS only",  "Fastest on iOS (ANE)","Weight compression","Apple Neural Engine; best iPhone/iPad inference speed"],
  ["ONNX Runtime Mobile","Android + iOS",     "Very Good",         "Full quantization",  "Best cross-platform; train PyTorch -> export ONNX -> deploy both"],
  ["PyTorch Mobile",     "Android + iOS",     "Slower",            "Dynamic quant",      "Intuitive for researchers; heavier binary; less mobile-optimized"],
];

function makeFrameworkTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Framework",    COLORS.headerBg, 1800),
      hCell("Platform",     COLORS.headerBg, 1600),
      hCell("Speed",        COLORS.headerBg, 1600),
      hCell("Quantization", COLORS.headerBg, 1600),
      hCell("Notes",        COLORS.headerBg, 2700),
    ],
  });

  const dataRows = fwRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, fwColWidths[ci],
              ci === 0, ci === 0 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: fwTotal, type: WidthType.DXA },
    columnWidths: fwColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── PHASE ROADMAP TABLE ──────────────────────────────────────────────────────
const phaseColWidths = [1400, 1600, 2000, 4300];
const phaseTotal = phaseColWidths.reduce((a, b) => a + b, 0);

const phaseRows = [
  ["Phase 0","Week 1-2",  "Foundation",           "Color coding research, dev environment setup, dataset download, Roboflow/HuggingFace accounts"],
  ["Phase 1","Week 2-5",  "AI Model Training",    "YOLOv11n-seg training on merged datasets (Google Colab), INT8 quantization, TFLite + CoreML export"],
  ["Phase 2","Week 5-9",  "Flutter App MVP",      "Camera integration, TFLite inference, color mask overlays, legend panel, results screen"],
  ["Phase 3","Week 9-10", "Field Testing",        "Manual scanning at dumping ground, performance validation, misdetection logging"],
  ["Phase 4","Week 10-14","Model Improvement",    "Collect failed images, CVAT/Roboflow labeling, fine-tune on new data, OTA model update via Firebase"],
  ["Phase 5","Month 4-6", "Advanced Features",    "Waste quantity estimation, GPS dump mapping, analytics dashboard, multi-language, offline mode"],
  ["Phase 6","Month 6+",  "Robot Integration",    "Same YOLOv11 model on Jetson Orin Nano, ROS2, pick-and-place arm for 7-stream waste sorting robot"],
];

function makePhaseTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Phase",       COLORS.headerBg, 1400),
      hCell("Timeline",    COLORS.headerBg, 1600),
      hCell("Milestone",   COLORS.headerBg, 2000),
      hCell("Deliverables",COLORS.headerBg, 4300),
    ],
  });

  const dataRows = phaseRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, phaseColWidths[ci],
              ci <= 1, ci === 0 ? COLORS.primary : ci === 1 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: phaseTotal, type: WidthType.DXA },
    columnWidths: phaseColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── TECH STACK TABLE ─────────────────────────────────────────────────────────
const tsColWidths = [2000, 3000, 4300];
const tsTotal = tsColWidths.reduce((a, b) => a + b, 0);

const techStackRows = [
  ["Mobile App",         "Flutter (Dart)",                        "Single codebase for Android + iOS; custom painter for overlays"],
  ["On-device Inference","TFLite (Android) / Core ML (iOS)",      "Hardware-accelerated; sub-14ms per frame for real-time 30 FPS"],
  ["AI Model",           "YOLOv11n-seg (custom trained)",         "Instance segmentation; 7-class waste; 22% fewer params than v8"],
  ["Model Training",     "Python + Ultralytics + Google Colab",   "GPU training with augmentation; export to TFLite INT8 + CoreML"],
  ["Training Datasets",  "TACO + TrashBox + RealWaste + DetectWaste","28,000+ combined images; unified 7-class label mapping"],
  ["Model Hosting",      "Hugging Face Hub / Firebase ML",        "Version control for models; OTA updates to deployed app"],
  ["OTA Updates",        "Firebase Remote Config",                "Push new model versions without app store re-submission"],
  ["Analytics Backend",  "Firebase + Custom Web Dashboard",       "Scan history, waste composition trends, location heatmaps"],
  ["Robot Compute",      "NVIDIA Jetson Orin Nano (8GB)",         "60+ FPS inference; ROS2 compatible; pick-and-place integration"],
  ["Labeling Tools",     "CVAT / Roboflow",                       "Field image annotation for continuous model improvement loop"],
];

function makeTechStackTable() {
  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Layer",       COLORS.headerBg, 2000),
      hCell("Technology",  COLORS.headerBg, 3000),
      hCell("Notes",       COLORS.headerBg, 4300),
    ],
  });

  const dataRows = techStackRows.map((row, i) =>
    new TableRow({
      children: row.map((cell, ci) =>
        dCell(cell, i % 2 === 0 ? COLORS.white : COLORS.rowAlt, tsColWidths[ci],
              ci <= 1, ci === 0 ? COLORS.secondary : COLORS.dark)
      ),
    })
  );

  return new Table({
    width: { size: tsTotal, type: WidthType.DXA },
    columnWidths: tsColWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ─── BUILD DOCUMENT ───────────────────────────────────────────────────────────
const doc = new Document({
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [
          { level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
          { level: 1, format: LevelFormat.BULLET, text: "\u25E6", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 1080, hanging: 360 } } } },
        ],
      },
    ],
  },
  styles: {
    default: { document: { run: { font: "Arial", size: 20, color: COLORS.dark } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 36, bold: true, font: "Arial", color: COLORS.primary },
        paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 28, bold: true, font: "Arial", color: COLORS.secondary },
        paragraph: { spacing: { before: 280, after: 140 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, font: "Arial", color: COLORS.accent },
        paragraph: { spacing: { before: 220, after: 100 }, outlineLevel: 2 } },
    ],
  },
  sections: [
    // ── COVER PAGE ──────────────────────────────────────────────────────────
    {
      properties: {
        page: {
          size: { width: 12240, height: 15840 },
          margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
        },
      },
      children: [
        ...spacer(6),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 0, after: 200 },
          children: [new TextRun({ text: "WASTE ANALYZER AI", bold: true, size: 64, font: "Arial", color: COLORS.primary })]
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 0, after: 160 },
          children: [new TextRun({ text: "Smart Waste Detection & Segregation System", size: 36, font: "Arial", color: COLORS.secondary })]
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 0, after: 400 },
          border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: COLORS.accent, space: 2 } },
          children: [new TextRun({ text: "Deep Research Report & Full Project Plan", size: 28, italic: true, font: "Arial", color: COLORS.gray })]
        }),
        ...spacer(2),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "Phase 1 to Phase 6  |  Mobile App  |  Robot Integration", size: 24, font: "Arial", color: COLORS.gray })]
        }),
        ...spacer(2),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "Date: March 25, 2026", size: 20, font: "Arial", color: COLORS.gray })]
        }),
        new Paragraph({ children: [new PageBreak()] }),
      ],
    },

    // ── MAIN CONTENT ─────────────────────────────────────────────────────────
    {
      properties: {
        page: {
          size: { width: 12240, height: 15840 },
          margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: COLORS.accent, space: 1 } },
            children: [
              new TextRun({ text: "Waste Analyzer AI  |  Research & Project Plan", bold: true, size: 18, font: "Arial", color: COLORS.secondary }),
            ]
          })]
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            border: { top: { style: BorderStyle.SINGLE, size: 4, color: COLORS.accent, space: 1 } },
            alignment: AlignmentType.RIGHT,
            children: [
              new TextRun({ text: "Page ", size: 16, font: "Arial", color: COLORS.gray }),
              new TextRun({ children: [PageNumber.CURRENT], size: 16, font: "Arial", color: COLORS.gray }),
              new TextRun({ text: " of ", size: 16, font: "Arial", color: COLORS.gray }),
              new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, font: "Arial", color: COLORS.gray }),
            ]
          })]
        }),
      },
      children: [

        // ── SECTION 1: EXECUTIVE SUMMARY ──────────────────────────────────
        heading1("1. Executive Summary"),
        body("This document presents the complete research findings and development plan for the Waste Analyzer AI — a mobile application that uses real-time AI computer vision to detect, classify, and color-highlight different types of waste in dumping grounds. The ultimate goal is to power a physical robot capable of autonomously segregating mixed waste on dumping grounds."),
        ...spacer(1),
        body("The project is structured in 6 phases, starting from AI model training (Phase 1) through a mobile field-testing app (Phases 2-5) and culminating in robot integration (Phase 6). The same YOLOv11 segmentation model trained for the mobile app will be deployed on an NVIDIA Jetson compute module for the robot."),
        ...spacer(1),
        note("Key finding: No single global standard for waste color coding exists, but strong regional conventions allow us to define a practical 7-color system for the app. YOLOv11-nano with instance segmentation is the recommended model — it achieves sub-14ms inference on mobile hardware while maintaining >85% mAP on waste detection tasks."),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 2: WASTE COLOR CODING ─────────────────────────────────
        heading1("2. Waste Color Coding — Global Research"),
        body("Extensive research across ISO standards, EU directives, UN guidelines, and regional waste management systems reveals no single binding global standard for waste bin colors. However, strong regional conventions have converged into a practical de facto consensus, particularly for the EU, USA, India, UK, and Australia."),
        ...spacer(1),

        heading2("2.1 Key Standards Researched"),
        bullet("EN 840 (European standard for mobile waste containers) — Recommends Blue=Paper, Yellow=Plastic/Metal, Green=Glass, Brown=Organic, Gray/Black=Residual. Not legally binding."),
        bullet("EU Waste Framework Directive 2008/98/EC (revised 2018) — Mandates separate collection of paper, metal, plastic, glass, and bio-waste by 2025, but does NOT specify colors."),
        bullet("India SWM Rules 2016 — Green=Wet/Biodegradable, Blue=Dry/Recyclable, Black=Domestic Hazardous."),
        bullet("WHO Biomedical Waste Standards — Yellow=Infectious/Anatomical, Red=Contaminated Sharps. Healthcare settings only."),
        bullet("ISO 14001 — Environmental management standard; does not specify bin colors."),
        ...spacer(1),

        heading2("2.2 Chosen Color System for App"),
        body("Based on global research, the following 7-color system was selected for the Waste Analyzer AI app, balancing the most widely recognized conventions while avoiding color conflicts (e.g., Green is used for both Organic and Glass in different regions — we resolve this by using Teal for Glass):"),
        ...spacer(1),
        makeColorTable(),
        ...spacer(1),
        note("Metal uses Gray/Silver (not Yellow) to differentiate from Plastic (Yellow), since both may appear in the same scene. Glass uses Teal to avoid conflict with Organic Green — Teal is visually distinct and increasingly used in digital waste management interfaces."),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 3: AI MODEL RESEARCH ──────────────────────────────────
        heading1("3. AI Model Research — Waste Detection"),
        body("Research was conducted across academic papers (2023-2025), benchmark leaderboards, and production deployment case studies to identify the optimal model architecture for real-time waste detection and instance segmentation on mobile devices."),
        ...spacer(1),

        heading2("3.1 Model Comparison"),
        body("The YOLO (You Only Look Once) family dominates waste detection research due to its real-time single-pass architecture. Below is a comparison of leading models evaluated on waste detection tasks:"),
        ...spacer(1),
        makeModelTable(),
        ...spacer(1),
        note("Recommendation: YOLOv11n-seg (nano segmentation variant) for the mobile app. It delivers the best speed-to-accuracy tradeoff, achieves sub-14ms inference on mid-range Android devices, and has 22% fewer parameters than YOLOv8 with comparable accuracy. FastSAM is used alongside for high-quality segmentation mask rendering."),
        ...spacer(1),

        heading2("3.2 Architecture Strategy"),
        body("The recommended pipeline for the Waste Analyzer AI app combines two complementary models:"),
        bullet("YOLOv11n-seg — Primary model for real-time detection + instance segmentation at 30+ FPS on device"),
        bullet("FastSAM — Used server-side or on-demand for high-quality mask refinement of captured still images"),
        bullet("For the robot (Phase 6): YOLOv11s-seg (small variant) on NVIDIA Jetson Orin Nano at 60+ FPS"),
        ...spacer(1),

        heading2("3.3 Performance Context"),
        body("For real-time camera inference at 30 FPS, the model must complete inference within ~33ms per frame. Key benchmarks:"),
        bullet("YOLOv11 nano: 2.8–13.5ms per frame (357 FPS in optimal conditions)"),
        bullet("YOLOv8 nano: ~14-20ms per frame on GPU delegate"),
        bullet("Minimum target: 20 FPS on mid-range Android (Snapdragon 700 series or equivalent)"),
        bullet("Target accuracy: >70% mAP on real dumping ground images after fine-tuning"),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 4: DATASETS ───────────────────────────────────────────
        heading1("4. Training Datasets"),
        body("Eight primary public datasets were identified for training and evaluation. The strategy is to combine the four strongest datasets (TACO + TrashBox + RealWaste + DetectWaste) for training, and use TACO as the primary evaluation benchmark."),
        ...spacer(1),
        makeDatasetTable(),
        ...spacer(1),

        heading2("4.1 Dataset Strategy"),
        bullet("Primary Training Set: Combine DetectWaste (28,000+) + TrashBox (17,785) + RealWaste (4,752) + TACO (1,500) = ~52,000 images"),
        bullet("Label Remapping: All datasets will be remapped to the 7 unified classes: organic, plastic, metal, glass, paper, hazardous, general"),
        bullet("Augmentation: Random rotation, brightness/contrast jitter, mosaic tiling, blur, horizontal flip, scale variation"),
        bullet("Evaluation Benchmark: TACO instance segmentation benchmark for mAP@50 and mAP@50:95 scores"),
        bullet("Field Data Loop: After Phase 3 field testing, real dumping ground images will be labeled and added to training data"),
        ...spacer(1),

        note("TrashNet (2,527 images, studio white background) is NOT included in training — its controlled conditions would introduce distribution shift and degrade real-world performance. It can be used for initial sanity checks only."),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 5: MOBILE FRAMEWORKS ──────────────────────────────────
        heading1("5. Mobile AI Frameworks"),
        body("Four mobile AI inference frameworks were evaluated for deploying the YOLOv11 model in the Flutter app for real-time camera inference."),
        ...spacer(1),
        makeFrameworkTable(),
        ...spacer(1),

        heading2("5.1 Recommendation"),
        bullet("Android-first deployment: TFLite (LiteRT) — GPU delegate enables hardware-accelerated inference on all modern Android devices. YOLOv11 exports natively to TFLite via Ultralytics CLI."),
        bullet("iOS deployment: Core ML — Apple Neural Engine (ANE) provides the fastest possible inference on iPhone/iPad. YOLOv11 exports to Core ML via Ultralytics CLI."),
        bullet("Cross-platform (single file): ONNX Runtime Mobile — train in PyTorch, export to ONNX, deploy on both Android and iOS with one model file."),
        ...spacer(1),

        heading2("5.2 Quantization Strategy"),
        body("INT8 post-training quantization is applied to reduce model size by 4x and increase inference speed by 2-3x with minimal accuracy loss (<1-2% mAP reduction):"),
        bullet("Full INT8 quantization: ~4MB model size (vs ~16MB FP32) for YOLOv11 nano"),
        bullet("Representative dataset calibration: 500 images from training set used for calibration"),
        bullet("GPU delegate: Falls back to CPU gracefully on unsupported devices"),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 6: EXISTING APPS ──────────────────────────────────────
        heading1("6. Existing Apps & Market Analysis"),

        heading2("6.1 Consumer Mobile Apps"),
        bullet("Oscar Pocket (Intuitive AI) — Most direct competitor. Generative AI camera; point at item; get bin assignment. 100,000+ product database. Location-aware rules."),
        bullet("RecycleCoach — Address-specific rules and reminders. No real-time camera scan."),
        bullet("iRecycle (Earth911) — 1.6M+ recycling locations for 350+ materials. Directory-based, no AI camera."),
        bullet("Litterati — LitterAI scans images, tags litter by brand/material. Community crowd-sourced mapping."),
        ...spacer(1),

        heading2("6.2 Industrial Fixed-Installation Systems"),
        bullet("Greyparrot Analyzer — 111 waste categories, 95%+ accuracy, conveyor belt mounted. Used in recycling facilities."),
        bullet("Oscar Sort (Intuitive AI) — Deployed in 300+ sites globally (JPMorgan, Nike, ASU campuses)."),
        bullet("TrashBot (CleanRobotics) — AI sorting at point of disposal; 95% stream accuracy."),
        bullet("Bin-e — Automated sorting + compaction; tracks fill levels; data reporting."),
        ...spacer(1),

        heading2("6.3 Market Gap"),
        body("The consumer mobile real-time camera scanning space has very few mature players. Most existing apps are directory-based or require typing an item name. No app currently provides real-time instance segmentation with color overlays on a live camera feed for use in actual dumping grounds. This is the key differentiator of the Waste Analyzer AI app."),
        note("Oscar Pocket is the closest competitor but focuses on household item identification (packaged products). Our app targets dumping ground waste piles — a completely different, underserved use case."),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 7: PROJECT PLAN ───────────────────────────────────────
        heading1("7. Full Project Plan — Phase by Phase"),
        ...spacer(1),
        makePhaseTable(),
        ...spacer(1),

        heading2("7.1 Phase 1 Detail — AI Model Training Pipeline"),
        body("Phase 1 is the foundation of the entire project. All subsequent phases depend on a well-trained YOLOv11 segmentation model."),
        ...spacer(1),

        heading3("Step 1: Environment Setup"),
        bullet("Install Python 3.10+, Ultralytics (pip install ultralytics), CUDA toolkit"),
        bullet("Google Colab Pro recommended for GPU training (A100 or T4 GPU)"),
        bullet("Register on Roboflow for dataset management and augmentation pipeline"),
        bullet("Register on Hugging Face Hub for model versioning and storage"),
        ...spacer(1),

        heading3("Step 2: Dataset Preparation"),
        bullet("Download TACO, TrashBox, RealWaste, DetectWaste datasets"),
        bullet("Remap all labels to 7 unified classes using Python label mapper script"),
        bullet("Convert all annotations to YOLO format (class cx cy w h per line)"),
        bullet("Apply augmentation pipeline: 3x dataset expansion via Roboflow augmentations"),
        bullet("Split: 80% train / 10% validation / 10% test"),
        ...spacer(1),

        heading3("Step 3: Model Training"),
        bullet("Base model: yolo11n-seg.pt (pretrained on COCO for transfer learning)"),
        bullet("Training: yolo train model=yolo11n-seg.pt data=waste.yaml epochs=100 imgsz=640"),
        bullet("Batch size: 16 (A100) or 8 (T4); learning rate: 0.01 with cosine annealing"),
        bullet("Monitor: mAP@50, mAP@50:95, confusion matrix per class"),
        bullet("Target: >70% mAP@50 on TACO benchmark before export"),
        ...spacer(1),

        heading3("Step 4: Model Export & Optimization"),
        bullet("Export to TFLite INT8: yolo export model=best.pt format=tflite int8=True"),
        bullet("Export to Core ML: yolo export model=best.pt format=coreml"),
        bullet("Export to ONNX: yolo export model=best.pt format=onnx"),
        bullet("Validate exported models: run inference on 100 test images; compare mAP to PyTorch original"),
        bullet("Target model size: <10MB TFLite INT8 for mobile deployment"),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 8: TECH STACK ─────────────────────────────────────────
        heading1("8. Full Technology Stack"),
        ...spacer(1),
        makeTechStackTable(),
        ...spacer(1),

        heading2("8.1 App Architecture (Flutter)"),
        body("The Flutter app processes frames from the device camera, runs inference using the on-device TFLite model, and renders colored segmentation masks as an overlay on the live camera preview using Flutter's CustomPainter API."),
        bullet("Camera Stream (30 FPS) -> Frame Buffer -> YOLOv11 TFLite Inference"),
        bullet("Detection Results [class, bbox, mask, confidence] -> Color Overlay Renderer"),
        bullet("Color Overlay (CustomPainter) + Legend Panel -> User sees live highlighted waste"),
        bullet("Capture button -> Freeze frame -> Detailed analysis (pie chart, counts, export)"),
        ...spacer(1),

        heading2("8.2 Robot Architecture (Phase 6)"),
        body("The robot deployment reuses the same YOLOv11 model, running on NVIDIA Jetson Orin Nano with ROS2 for robot control. Detection coordinates are converted to real-world pick-and-place coordinates using a calibrated camera-to-robot transform."),
        bullet("Stereo camera or RGBD sensor (Intel RealSense D435i recommended) for 3D positioning"),
        bullet("YOLOv11s-seg on Jetson Orin Nano: 60+ FPS with full INT8 TensorRT optimization"),
        bullet("ROS2 node: Detection results -> pick coordinates -> arm controller"),
        bullet("7-bin conveyor: Each detected waste class routes to dedicated segregation bin"),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 9: RISKS & MITIGATIONS ───────────────────────────────
        heading1("9. Risks & Mitigations"),
        ...spacer(1),

        heading2("9.1 Technical Risks"),
        bullet("Risk: Model accuracy drops on real dumping ground (out-of-distribution images)"),
        bullet("Mitigation: Phase 3 field testing + active learning loop (collect, label, retrain)"),
        ...spacer(1),
        bullet("Risk: Inference too slow on low-end Android devices"),
        bullet("Mitigation: INT8 quantization + GPU delegate; fallback to 15 FPS mode"),
        ...spacer(1),
        bullet("Risk: Organic vs General waste confusion (visually similar)"),
        bullet("Mitigation: Add more organic waste samples; use confidence threshold display in UI"),
        ...spacer(1),

        heading2("9.2 Data Risks"),
        bullet("Risk: Training datasets don't represent Indian dumping ground conditions"),
        bullet("Mitigation: Field data collection in Phase 3; label 500+ real images for fine-tuning"),
        ...spacer(1),
        bullet("Risk: Label noise in community-sourced datasets (Open Litter Map)"),
        bullet("Mitigation: Exclude Open Litter Map from primary training; use only curated datasets"),

        ...spacer(1),
        new Paragraph({ children: [new PageBreak()] }),

        // ── SECTION 10: SUCCESS METRICS ───────────────────────────────────
        heading1("10. Success Metrics"),
        ...spacer(1),

        heading2("Phase 1 (Model Training)"),
        bullet("mAP@50 > 70% on TACO benchmark"),
        bullet("Inference time < 33ms on Snapdragon 700 series (30 FPS budget)"),
        bullet("Model size < 10MB (TFLite INT8)"),
        bullet("All 7 waste classes detected with F1 score > 0.65"),
        ...spacer(1),

        heading2("Phase 2 (App MVP)"),
        bullet("Real-time overlay renders at minimum 20 FPS on test device"),
        bullet("Color masks visually distinguish all 7 waste types correctly"),
        bullet("App launches and begins detection in < 3 seconds"),
        ...spacer(1),

        heading2("Phase 3 (Field Testing)"),
        bullet("Correct classification rate > 65% on first field visit"),
        bullet("User (tester) can clearly see color distinctions in outdoor lighting"),
        bullet("At least 200 real-world failure images collected for Phase 4 retraining"),
        ...spacer(1),

        heading2("Phase 6 (Robot)"),
        bullet("Robot correctly segregates > 80% of mixed waste by material type"),
        bullet("Processing throughput: > 10 items/minute sorting speed"),
        bullet("False positive rate < 10% for hazardous waste misclassification"),

        ...spacer(1),

        // ── CLOSING ────────────────────────────────────────────────────────
        heading1("11. Conclusion"),
        body("The Waste Analyzer AI project is well-positioned to deliver a unique and impactful waste management solution. The combination of state-of-the-art YOLOv11 instance segmentation, a well-designed 7-color coding system, and a practical phase-by-phase approach — starting from a manual field-testing app and evolving into an autonomous robot — provides a clear and executable path."),
        ...spacer(1),
        body("The technology stack is proven, the datasets are publicly available, and the development tools (Flutter, Ultralytics, TFLite) are mature and well-documented. The biggest risk — model performance on real Indian dumping grounds — is directly addressed through the Phase 3 field testing and active learning loop built into Phase 4."),
        ...spacer(1),
        note("This document covers Phase 0 research through Phase 6 robot integration. Phase 1 (AI model training pipeline) and Phase 2 (Flutter app development) are beginning immediately in parallel."),

      ],
    },
  ],
});

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync("C:/waste_analyzer/docs/Waste_Analyzer_Research_Plan.docx", buffer);
  console.log("SUCCESS: DOCX written to C:/waste_analyzer/docs/Waste_Analyzer_Research_Plan.docx");
}).catch((err) => {
  console.error("ERROR:", err);
  process.exit(1);
});
