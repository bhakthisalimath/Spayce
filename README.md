# Crowd Stress Detector (P2PNet demo branch)

Crowd Stress Detector is a hackathon MVP for proactive venue safety. It analyses crowd video, counts and follows people, estimates congestion risk per zone, and raises explainable alerts before crowd pressure becomes dangerous.

## What this branch does

This branch (`final/p2pnet-demo`) is the version used for the final demo. Compared with `main` it changes two things:

1. **People counting uses P2PNet.** [P2PNet](https://github.com/TencentYoutuResearch/CrowdCounting-P2PNet) (Tencent Youtu, ICCV 2021) predicts one point per head. That is far more stable in dense crowds than the YOLOv8 + SAHI + ByteTrack boxes used on `main`. Points are linked between frames with greedy nearest-neighbour matching to give short trajectories (`core/p2pnet_detector.py`).
2. **The risk forecast is rule-based.** No trained model decides the risk score or its forecast:
   - `core/risk.py` computes the Crowd Stress Risk (`0.0`–`1.0`) as a weighted sum of density, density growth, zone congestion, movement slowdown, direction conflict, bottleneck pressure and anomaly count. The weights live in `core/config.py`.
   - The predicted risk 15 s ahead is a linear-trend extrapolation of the recent risk history, clamped to `0.0`–`1.0`.
   - Per-zone forecasts in `core/prediction.py` use an EMA-smoothed head count, a Gaussian-weighted trend and inter-zone flow. From those come the predicted count and the time until each zone reaches its capacity limit.

   `core/prediction.py` also holds an experimental small network (TCN + GCN, inspired by [BINTS](https://github.com/kaist-dmlab/BINTS)) that trains online while the video plays. Its output is blended into the per-zone count forecast at **30% at most**, and only after it has trained. It does not affect the headline risk score. In testing it did not beat the rule-based trend, so the rule-based path is what the demo relies on. The BINTS repository itself is **not** required. Without it, a built-in fallback is used and the app logs `[BINTS] Optional modules unavailable…` once at start-up. That message is expected.

## Core features

- Upload and process crowd video in a Streamlit dashboard
- P2PNet head-point counting, with nearest-neighbour IDs for movement trails
- Heatmap overlay of crowd density hotspots
- Zone grid with green/yellow/red status from count vs. a per-zone capacity limit
- Explainable Crowd Stress Risk score and short-horizon (≈15 s) forecast
- Per-zone time-to-critical estimates and inter-zone flow
- Anomaly detection: density spikes, direction conflict, stopped flow near exits, clustering near bottlenecks
- Alerts, operator recommendations and a PDF session report

## Project structure

```text
.
├── app/                     Streamlit UI (main.py, ui.py, theme.py)
├── core/
│   ├── p2pnet_detector.py   P2PNet inference + nearest-neighbour IDs
│   ├── prediction.py        per-zone forecast (rule-based trend + optional online NN)
│   ├── risk.py              risk score and rule-based risk forecast
│   ├── video_processor.py   frame loop tying everything together
│   ├── zones.py, metrics.py, heatmap.py, anomaly.py, recommendations.py, export.py
│   ├── detector.py          drawing helpers + legacy YOLO/SAHI path (not used for counting)
│   └── config.py            all weights, thresholds and zone layout
├── scripts/
│   └── patch_p2pnet_torchvision.py   makes upstream P2PNet run on current torchvision
├── tests/
├── third_party/             (not in Git) P2PNet checkout + weights go here
├── data/sample_videos/      (not in Git) input videos
└── outputs/                 (not in Git) processed videos, frame logs, reports
```

## Setup

Tested with Python 3.13 on macOS, CPU only.

1. Create and activate a virtual environment, then install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Get the P2PNet code and weights. They are **not** in this repository (see [Third-party code and weights](#third-party-code-and-weights)). Clone the official repo into `third_party/` and check out the commit this demo was tested with:

   ```bash
   git clone https://github.com/TencentYoutuResearch/CrowdCounting-P2PNet.git third_party/CrowdCounting-P2PNet
   git -C third_party/CrowdCounting-P2PNet checkout 5c91a81
   python scripts/patch_p2pnet_torchvision.py
   ```

   The upstream repo already contains the trained weights at `weights/SHTechA.pth` (ShanghaiTech Part A, ~86 MB). Check it with:

   ```bash
   shasum -a 256 third_party/CrowdCounting-P2PNet/weights/SHTechA.pth
   # 506047732b128ff09efef18e94bfacbe35fcfef300e5e9eeeece259b0488c63f
   ```

   The patch script makes two changes. It fixes upstream `util/misc.py`, which misreads torchvision `0.2x` as `0.2`. It also sets `pretrained=False` on the VGG16 backbone, because the full model is loaded from `SHTechA.pth` and no ImageNet download is needed. Running it twice is safe.

   To keep the checkout somewhere else, set `P2PNET_ROOT` to the folder that contains `models/`. `~/CrowdCounting-P2PNet` is also found automatically.

3. Run the app:

   ```bash
   streamlit run app/main.py
   ```

   Open the URL Streamlit prints. P2PNet loads on CPU when processing starts.

4. Optional: run the tests.

   ```bash
   python -m pytest tests
   ```

## How to use

1. Upload a crowd video (`.mp4`, `.mov`, `.avi`, `.mkv`), or place one in `data/sample_videos/` and pick it from the sample-video dropdown. Git ignores that folder's contents.
2. Set the sidebar controls: zone capacity limit, detection confidence (default `0.35`) and frame stride (default `5`).
3. Process the session. The processed video goes to `outputs/processed/` and a per-frame CSV log to `outputs/logs/`.
4. Review the risk score and forecast, the zone status, alerts and recommendations, and the trend charts.
5. Export the PDF summary.

## Configuration

Risk weights, anomaly thresholds, zone layout and adjacency, and prediction weights all live in `core/config.py`.

## Third-party code and weights

| Component | Licence | In Git? |
|---|---|---|
| P2PNet code and `SHTechA.pth` weights | Tencent P2PNet licence: BSD-style terms, plus a condition that use is **for academic research only** | No. Clone it as described in Setup |
| BINTS (optional) | See upstream repository | No. It is not needed |
| Python packages | Their own licences, installed via `requirements.txt` | No |

Because of the academic-use condition, this repository does not redistribute P2PNet source or weights. Anyone running the demo gets them directly from Tencent's repository under its licence. If you use this project outside academic research, check the P2PNet licence first.

`third_party/`, `BINTS/`, `*.pth`, `outputs/`, video files and Python caches are all listed in `.gitignore`.

## Known limitations

- Nearest-neighbour IDs are frame-to-frame only, so IDs can switch in very dense crowds. Counts are reliable, but individual trajectories are approximate.
- The forecast is a short-horizon trend, not a learned model. It reacts to change but cannot anticipate events that have not started.
- CPU inference is slow on full-HD frames. Raise the frame stride for faster processing.

## Future improvements

- Proper point tracking (for example a Kalman filter with Hungarian matching) for P2PNet heads
- A learned forecaster that beats the rule-based trend on held-out footage
- Webcam / RTSP live stream ingestion
- Calibrated floor-plane density estimation
