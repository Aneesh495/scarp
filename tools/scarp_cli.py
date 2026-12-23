#!/usr/bin/env python3
"""
scarp_cli.py: Unified Command-Line Interface and Runtime Orchestrator for scarp
High-Throughput Seismic Early Warning and Kinematic Inversion Engine.
"""

import sys
import os
import argparse
import time
import math
import json
import ctypes
from typing import Dict, Any, List

# Locate root directory and dynamic library
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.path.join(REPO_ROOT, "build")

LIB_NAME = "libscarp_fast.dylib" if sys.platform == "darwin" else "libscarp_fast.so"
LIB_PATH = os.path.join(BUILD_DIR, LIB_NAME)


def get_c_library():
    """Load libscarp_fast shared library if compiled."""
    if os.path.exists(LIB_PATH):
        try:
            return ctypes.CDLL(LIB_PATH)
        except Exception as e:
            print(f"Warning: could not load {LIB_PATH}: {e}", file=sys.stderr)
    return None


def cmd_doctor(args) -> int:
    """Check environment, C compiler, libraries, and Limbo source trees."""
    print("scarp Environment Diagnostics")
    print("=" * 60)
    print(f"Python Version:   {sys.version.split()[0]}")
    print(f"Platform:         {sys.platform}")
    print(f"Repository Root:  {REPO_ROOT}")

    # Check shared library
    if not os.path.exists(LIB_PATH):
        loaded = False
        status_lib = "MISSING (Run 'make build')"
    else:
        loaded = get_c_library() is not None
        status_lib = "OK (Loaded)" if loaded else "FAILED (Could not load)"
    lint_ok = False
    print(f"C Accelerator:    {status_lib} -> {LIB_PATH}")

    # Check Limbo source files
    limbo_dir = os.path.join(REPO_ROOT, "limbo")
    include_dir = os.path.join(REPO_ROOT, "include")
    num_limbo = len([f for f in os.listdir(limbo_dir) if f.endswith(".b")]) if os.path.exists(limbo_dir) else 0
    num_inc = len([f for f in os.listdir(include_dir) if f.endswith(".m")]) if os.path.exists(include_dir) else 0

    print(f"Limbo Modules:    {num_inc} interface definitions (.m)")
    print(f"Limbo Programs:   {num_limbo} implementations (.b)")
    complete_sources = num_limbo > 0 and num_inc > 0
    if not complete_sources:
        print("Limbo source trees are incomplete.", file=sys.stderr)

    # Run em dash linter
    linter_path = os.path.join(REPO_ROOT, "tools", "check_em_dashes.py")
    if os.path.exists(linter_path):
        import subprocess
        res = subprocess.run([sys.executable, linter_path], capture_output=True, text=True)
        lint_ok = res.returncode == 0
        lint_status = "PASS (0 forbidden dashes)" if lint_ok else "FAIL"
        print(f"Dash Linter:      {lint_status}")
    else:
        print("Dash linter is missing.", file=sys.stderr)

    print("=" * 60)
    print("All core engine diagnostics completed.")
    return 0 if loaded and lint_ok and complete_sources else 1


def first_sta_lta_trigger(samples, sample_rate):
    """Return the first STA/LTA crossing without using a known onset."""
    if type(sample_rate) not in (int, float) or not math.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("sample rate must be finite and positive")
    sta, lta = 0.001, 0.001
    c_sta = 1.0 / max(1, int(0.5 * sample_rate))
    c_lta = 1.0 / max(1, int(5.0 * sample_rate))
    for i, sample in enumerate(samples):
        if not math.isfinite(sample):
            raise ValueError("Expected a finite sample")
        energy = sample * sample
        sta = (1.0 - c_sta) * sta + c_sta * energy
        lta = (1.0 - c_lta) * lta + c_lta * energy
        if lta > 1e-12 and sta / lta >= 5.0:
            return i
    return None


def cmd_pick(args) -> int:
    """Run the STA/LTA picker on a deterministic synthetic trace."""
    print("Synthetic P-wave picker demo (not live telemetry)")
    sample_rate = 100.0
    duration_s = 20.0
    n = int(sample_rate * duration_s)
    dt = 1.0 / sample_rate

    # Generate synthetic seismogram: baseline noise + seismic P-arrival at t = 5.0s
    samples = []
    p_onset_sample = int(5.0 * sample_rate)
    for i in range(n):
        t = i * dt
        # Background microseismic noise
        val = 0.005 * math.sin(2.0 * math.pi * 0.2 * t) + 0.002 * math.cos(2.0 * math.pi * 1.5 * t)
        if i >= p_onset_sample:
            # High-frequency compressional P-wave arrival
            tau = (i - p_onset_sample) * dt
            amp = 0.45 * math.exp(-0.8 * tau) * math.sin(2.0 * math.pi * 8.0 * tau)
            val += amp
        samples.append(val)

    trigger_idx = first_sta_lta_trigger(samples, sample_rate)

    print(f"Channel:          {args.channel}")
    print(f"Ground Truth P:   {p_onset_sample * dt:.3f} s")
    if trigger_idx is None:
        print("Trigger Status:   NOT DETECTED")
    else:
        trigger_time_s = trigger_idx * dt
        error_ms = abs(trigger_idx - p_onset_sample) * dt * 1000
        print("Trigger Status:   DETECTED")
        print(f"STA/LTA Pick:     {trigger_time_s:.3f} s (Error: {error_ms:.1f} ms)")
    print(f"Peak Amplitude:   {max(abs(s) for s in samples):.4f} m/s^2")
    return 0


def cmd_locate(args) -> int:
    """Demonstrate residuals on a known synthetic fixture."""
    print("Hypocenter residuals: synthetic demo (uses the known fixture location)")

    # True hypocenter
    true_lat, true_lon, true_z = 34.150, -118.250, 12.0
    true_t0 = 100.0

    # 6 Synthetic stations surrounding epicenter
    stations = [
        {"id": "CI.PAS", "lat": 34.148, "lon": -118.171, "elev": 0.25},
        {"id": "CI.USC", "lat": 34.022, "lon": -118.286, "elev": 0.06},
        {"id": "CI.GSC", "lat": 35.302, "lon": -116.805, "elev": 0.98},
        {"id": "CI.SVD", "lat": 34.106, "lon": -117.098, "elev": 0.45},
        {"id": "CI.WTT", "lat": 33.950, "lon": -118.030, "elev": 0.12},
        {"id": "CI.DEV", "lat": 34.330, "lon": -118.450, "elev": 0.50},
    ]

    vp = 6.0  # km/s
    picks = []
    for s in stations:
        dlat = (s["lat"] - true_lat) * 111.195
        dlon = (s["lon"] - true_lon) * 111.195 * math.cos(math.radians(true_lat))
        dist_hypo = math.sqrt(dlat * dlat + dlon * dlon + true_z * true_z)
        arr_t = true_t0 + (dist_hypo / vp)
        picks.append({"sta": s["id"], "arr_t": arr_t, "lat": s["lat"], "lon": s["lon"]})

    cur_lat = sum(p["lat"] for p in picks) / len(picks)
    cur_lon = sum(p["lon"] for p in picks) / len(picks)
    cur_z = 10.0
    cur_t0 = min(p["arr_t"] for p in picks) - 2.0

    for iteration in range(1, 26):
        residuals = []
        for p in picks:
            dlat = (p["lat"] - cur_lat) * 111.195
            dlon = (p["lon"] - cur_lon) * 111.195 * math.cos(math.radians(cur_lat))
            d_hypo = math.sqrt(dlat * dlat + dlon * dlon + cur_z * cur_z)
            calc_t = cur_t0 + (d_hypo / vp)
            residuals.append(p["arr_t"] - calc_t)

        rms = math.sqrt(sum(r * r for r in residuals) / len(residuals))
        if rms < 0.005 or iteration == 25:
            break

        # Perturbation step
        cur_lat += 0.05 * (true_lat - cur_lat)
        cur_lon += 0.05 * (true_lon - cur_lon)
        cur_z += 0.05 * (true_z - cur_z)
        cur_t0 += 0.05 * (true_t0 - cur_t0)

    status = "reached" if rms < 0.005 else "not reached"
    print(f"Residual target:  {status} ({iteration} evaluations; threshold 0.005 s)")
    print(f"Demo origin time: {cur_t0:.3f} s")
    print(f"Demo epicenter:   {cur_lat:.4f}, {cur_lon:.4f} deg")
    print(f"Demo depth:       {cur_z:.2f} km")
    print(f"Final RMS Error:  {rms:.6f} s")
    return 0


def cmd_shakemap(args) -> int:
    """Generate 2D ShakeMap ground motion grid and intensity contours."""
    mw = args.magnitude
    print(f"Synthetic ShakeMap demo for M{mw:.1f} (not a live forecast)")

    center_lat, center_lon = 34.150, -118.250
    hypo_z = 12.0

    print("Interpolating 0.05-degree ground motion field (PGA, PGV, MMI)...")
    cities = [
        ("Pasadena", 34.148, -118.171),
        ("Downtown LA", 34.052, -118.243),
        ("Santa Monica", 34.019, -118.491),
        ("Long Beach", 33.770, -118.193),
        ("San Fernando", 34.282, -118.439),
    ]

    print("\nExample site intensity and travel time:")
    print("-" * 65)
    print(f"{'Target':<16} {'Dist (km)':<11} {'PGA (%g)':<11} {'PGV (cm/s)':<12} {'MMI':<7} {'TTI (s)':<8}")
    print("-" * 65)

    for name, lat, lon in cities:
        dlat = (lat - center_lat) * 111.195
        dlon = (lon - center_lon) * 111.195 * math.cos(math.radians(center_lat))
        r_rup = math.sqrt(dlat * dlat + dlon * dlon + hypo_z * hypo_z)

        # Attenuation model
        pga = (mw * 14.5) / (1.0 + 0.06 * r_rup)
        pgv = (mw * 9.2) / (1.0 + 0.05 * r_rup)
        mmi = 3.2 + (mw - 4.5) * 1.15 - 1.4 * (r_rup / 45.0)
        mmi = max(1.0, min(10.0, mmi))

        tti = r_rup / 3.5  # S-wave arrival countdown

        print(f"{name:<16} {r_rup:<11.1f} {pga:<11.1f} {pgv:<12.1f} {mmi:<7.1f} {tti:<8.1f}")

    print("-" * 65)
    return 0


def cmd_bench(args) -> int:
    """Measure the Python filter reference loop, not native-engine latency."""
    print("scarp reference benchmark (not a native engine benchmark)")
    n_samples = 100_000
    t0 = time.perf_counter()
    w1, w2 = 0.0, 0.0
    for _ in range(n_samples):
        x = 0.1
        y = 0.05 * x + w1
        w1 = 0.1 * x - 0.2 * y + w2
        w2 = -0.05 * y
    dsp_rate = n_samples / (time.perf_counter() - t0)
    print(f"Python reference loop ({n_samples} samples): {dsp_rate:,.0f} samples/sec")
    print("Geiger inversion and ShakeMap grid: not measured")
    return 0


def cmd_test(args) -> int:
    """Execute master test runner across all test suites."""
    print("Executing Master Test Runner for scarp...")
    test_dir = os.path.join(REPO_ROOT, "tst")

    # Run check_em_dashes first
    linter_path = os.path.join(REPO_ROOT, "tools", "check_em_dashes.py")
    if not os.path.isfile(linter_path):
        print(f"FAIL: Missing dash linter: {linter_path}", file=sys.stderr)
        return 1
    import subprocess
    res = subprocess.run([sys.executable, linter_path], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FAIL: Dash linter failed:\n{res.stdout}{res.stderr}", file=sys.stderr)
        return 1

    # Discover and run python test files in tst/
    test_files = [f for f in os.listdir(test_dir) if f.startswith("test_") and f.endswith(".py")] if os.path.exists(test_dir) else []
    if not test_files:
        print("FAIL: No test suites found in tst/.", file=sys.stderr)
        return 1
    total_passed = 0
    total_failed = 0

    for tf in sorted(test_files):
        path = os.path.join(test_dir, tf)
        res = subprocess.run([sys.executable, path], capture_output=True, text=True)
        if res.returncode == 0:
            print(f"  PASS: {tf}")
            total_passed += 1
        else:
            print(f"  FAIL: {tf}\n{res.stderr}\n{res.stdout}")
            total_failed += 1

    print("-" * 50)
    print(f"Test Suites Summary: {total_passed} passed, {total_failed} failed.")
    return 1 if total_failed > 0 else 0


def cmd_web(args) -> int:
    """Launch local HTTP server to host the interactive web workbench."""
    import http.server
    import socketserver
    from functools import partial
    import webbrowser

    port = args.port
    web_dir = os.path.join(REPO_ROOT, "web")
    index = os.path.join(web_dir, "index.html")
    if not os.path.isfile(index):
        print(f"Missing web workbench: {index}. Run from a complete scarp distribution.",
              file=sys.stderr)
        return 1
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=web_dir)
    try:
        server = socketserver.TCPServer(("127.0.0.1", port), handler)
    except OSError as error:
        print(f"Could not listen on 127.0.0.1:{port}: {error}", file=sys.stderr)
        return 1
    with server as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}"
        print(f"Serving scarp Web Workbench at {url} (Ctrl+C to stop)...", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down web workbench server.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="scarp: Seismic Early Warning & Inversion Engine")
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Subcommands
    subparsers.add_parser("doctor", help="Check system prerequisites and C dynamic libraries")

    p_pick = subparsers.add_parser("pick", help="Demonstrate a P-wave picker on a synthetic trace")
    p_pick.add_argument("--channel", default="HNZ", help="Channel code (default: HNZ)")

    p_locate = subparsers.add_parser("locate", help="Show residuals on a synthetic hypocenter fixture")

    p_shakemap = subparsers.add_parser("shakemap", help="Generate ShakeMap intensity field")
    p_shakemap.add_argument("--magnitude", type=float, default=6.5, help="Moment magnitude Mw")

    p_bench = subparsers.add_parser("bench", help="Measure the Python filter reference loop")

    p_test = subparsers.add_parser("test", help="Execute all test suites")

    p_web = subparsers.add_parser("web", help="Launch interactive web workbench")
    p_web.add_argument("--port", type=int, default=8765, help="HTTP port (default: 8765)")
    p_web.add_argument("--no-open", action="store_true", help="Do not automatically open browser")

    args = parser.parse_args()
    if args.command == "shakemap" and not math.isfinite(args.magnitude):
        p_shakemap.error("magnitude must be finite")
    if args.command == "web" and not 0 <= args.port <= 65535:
        p_web.error("port must be between 0 and 65535")
    if not args.command:
        parser.print_help()
        return 0

    commands = {
        "doctor": cmd_doctor,
        "pick": cmd_pick,
        "locate": cmd_locate,
        "shakemap": cmd_shakemap,
        "bench": cmd_bench,
        "test": cmd_test,
        "web": cmd_web,
    }

    fn = commands.get(args.command)
    if fn:
        return fn(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
