"""Smoke tests using only synthetic circuits and signals."""
import io
import os
import re
import shutil
import subprocess

import matplotlib.pyplot as plt
import numpy as np
import pytest
import skrf
from scipy import signal


def test_rc_response_and_plot():
    resistance, capacitance, frequency = 1000, 1e-9, 100000
    _, response = signal.freqs(
        [1], [resistance * capacitance, 1], [2 * np.pi * frequency]
    )
    expected = 1 / (1 + 2j * np.pi * frequency * resistance * capacitance)
    assert response[0] == pytest.approx(expected)
    axes = plt.subplots()[1]
    axes.plot([0, frequency], [1, abs(response[0])])
    output = io.BytesIO()
    axes.figure.savefig(output, format="png")
    plt.close(axes.figure)
    assert output.getvalue().startswith(b"\x89PNG")


def test_sparameter_network_roundtrip():
    grid = skrf.Frequency.from_f([1e6, 2e6], unit="hz")
    network = skrf.Network(frequency=grid, s=np.full((2, 1, 1), 0.25), z0=50)
    assert np.allclose(network.z, 50 * (1 + 0.25) / (1 - 0.25))


def test_ngspice_rc(tmp_path):
    if os.environ.get("AMS_PROFILE") == "python":
        pytest.skip("Python-only ABI profile")
    spice = shutil.which(os.environ.get("AMS_NGSPICE", "ngspice"))
    assert spice, "ngspice is required for the AMS simulation profile"
    circuit = tmp_path / "synthetic.cir"
    circuit.write_text(
        "Synthetic RC smoke\n"
        "V1 in 0 AC 1\nR1 in out 1k\nC1 out 0 1n\n"
        ".control\nac lin 1 100k 100k\nprint vm(out)\n"
        "quit\n.endc\n.end\n",
        encoding="ascii",
    )
    result = subprocess.run(
        [spice, "-b", str(circuit)], cwd=tmp_path,
        capture_output=True, text=True, check=True, timeout=20,
    )
    match = re.search(r"vm\(out\)\s*=\s*([0-9.eE+-]+)", result.stdout)
    assert match, result.stdout + result.stderr
    assert float(match.group(1)) == pytest.approx(1 / np.hypot(1, 0.2 * np.pi), rel=1e-5)
