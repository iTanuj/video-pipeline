"""Mastering: two-pass loudnorm lands on target and copies the video stream.

Offline: the fixture is a generated testsrc2 + sine render, measured before and
after with the same FFmpeg ebur128 path the QA gate uses.
"""

from __future__ import annotations

import subprocess

import pytest

from studio import master, qa
from studio.media import FFMPEG


@pytest.fixture(scope="module")
def quiet_video(tmp_path_factory):
    """4 s vertical video whose audio sits well below the target."""
    path = tmp_path_factory.mktemp("master") / "quiet.mp4"
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1080x1920:rate=30:duration=4",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=4,volume=-8dB",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return path


@pytest.fixture(scope="module")
def peaky_video(tmp_path_factory):
    """4 s vertical video with a 10 dB transient every half second.

    This is the shape that failed on the pilot: the loudness reads as ordinary,
    but the transients leave the linear gain nowhere to go, so a naive two-pass
    master overshoots the true-peak ceiling. Measured: -22.8 LUFS, -10.3 dBTP
    going in, which forces roughly 9 dB of gain.
    """
    path = tmp_path_factory.mktemp("master") / "peaky.mp4"
    subprocess.run(
        [
            FFMPEG,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1080x1920:rate=30:duration=4",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=220:duration=4,volume=-2dB,"
            "aeval='val(0)*if(lt(mod(t,0.5),0.02),3,1)'",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return path


def test_quiet_fixture_is_below_target(quiet_video):
    loudness = qa.measure_loudness(quiet_video)
    assert loudness["integrated_lufs"] < master.TARGET_LUFS - 1.0


def test_master_reaches_the_target(quiet_video, tmp_path):
    output = tmp_path / "mastered.mp4"
    master.master(quiet_video, output)
    measured = qa.measure_loudness(output)["integrated_lufs"]
    assert measured == pytest.approx(master.TARGET_LUFS, abs=1.0)


def test_master_keeps_true_peak_under_the_ceiling(quiet_video, tmp_path):
    output = tmp_path / "mastered.mp4"
    master.master(quiet_video, output)
    peak = qa.measure_loudness(output)["true_peak_dbtp"]
    assert peak <= master.TRUE_PEAK + 0.2


def test_master_copies_the_video_stream(quiet_video, tmp_path):
    """Video is stream-copied, so the codec and dimensions survive untouched."""
    output = tmp_path / "mastered.mp4"
    master.master(quiet_video, output)
    streams = qa.probe_streams(output)["streams"]
    video = next(item for item in streams if item["codec_type"] == "video")
    assert video["codec_name"] == "h264"
    assert (video["width"], video["height"]) == (1080, 1920)


def test_master_keeps_the_duration(quiet_video, tmp_path):
    output = tmp_path / "mastered.mp4"
    master.master(quiet_video, output)
    assert qa.probe_streams(output)["duration"] == pytest.approx(
        qa.probe_streams(quiet_video)["duration"], abs=0.2
    )


def test_master_output_passes_the_loudness_gate(quiet_video, tmp_path):
    output = tmp_path / "mastered.mp4"
    master.master(quiet_video, output)
    measured = qa.measure_loudness(output)
    assert master.TARGET_LUFS - 1.0 <= measured["integrated_lufs"] <= master.TARGET_LUFS + 1.0
    assert measured["true_peak_dbtp"] <= master.TRUE_PEAK


def test_master_creates_missing_parent_directories(quiet_video, tmp_path):
    output = tmp_path / "deep" / "nested" / "final_mastered.mp4"
    master.master(quiet_video, output)
    assert output.exists()


def test_master_rejects_a_missing_input(tmp_path):
    with pytest.raises(FileNotFoundError):
        master.master(tmp_path / "absent.mp4", tmp_path / "out.mp4")


def test_measure_returns_the_loudnorm_statistics(quiet_video):
    stats = master.measure(quiet_video)
    for key in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
        assert key in stats


def test_apply_args_uses_the_measured_values(quiet_video, tmp_path):
    stats = master.measure(quiet_video)
    args = master.apply_args(quiet_video, tmp_path / "out.mp4", stats)
    spec = args[args.index("-af") + 1]
    assert "linear=true" in spec
    assert f"measured_I={stats['input_i']}" in spec
    assert "copy" in args


def test_master_defaults_match_the_platform_target():
    assert master.TARGET_LUFS == pytest.approx(-14.0)
    assert master.TRUE_PEAK == pytest.approx(-1.0)


# --- true-peak safety (review: master hit -0.5 dBTP at -14 LUFS) -------------


def test_apply_args_limits_before_and_after_the_gain(quiet_video, tmp_path):
    stats = master.measure(quiet_video)
    spec = master.apply_args(quiet_video, tmp_path / "out.mp4", stats)[
        master.apply_args(quiet_video, tmp_path / "out.mp4", stats).index("-af") + 1
    ]
    parts = spec.split(",")
    assert parts[0].startswith("alimiter=")
    assert parts[-1].startswith("alimiter=")
    assert any("loudnorm=" in part for part in parts)
    assert "attack=5" in parts[0]
    assert "release=50" in parts[0]
    assert "level=disabled" in parts[0]


def test_limiter_ceiling_is_below_the_true_peak_gate():
    """alimiter works on sample peaks, so it has to sit under the dBTP ceiling."""
    assert master.LIMITER_CEILING_DB < master.TRUE_PEAK
    assert master.LIMITER_CEILING_DB == pytest.approx(-1.5)


def test_master_holds_the_true_peak_on_a_peaky_mix(peaky_video, tmp_path):
    """The regression this exists for: -14 LUFS used to land at -0.5 dBTP."""
    output = tmp_path / "peaky_mastered.mp4"
    master.master(peaky_video, output)
    measured = qa.measure_loudness(output)
    assert measured["true_peak_dbtp"] <= master.TRUE_PEAK
    assert measured["integrated_lufs"] == pytest.approx(master.TARGET_LUFS, abs=1.0)


def test_master_reports_what_it_achieved(quiet_video, tmp_path):
    report = master.master_run(quiet_video, tmp_path / "reported.mp4")
    assert report.path.exists()
    assert report.target_lufs == pytest.approx(master.TARGET_LUFS)
    assert report.integrated_lufs == pytest.approx(master.TARGET_LUFS, abs=1.0)
    assert report.true_peak_dbtp <= master.TRUE_PEAK
    assert 1 <= report.attempts <= master.MAX_ATTEMPTS
    payload = report.as_dict()
    assert payload["attempts"] == report.attempts
    assert payload["path"].endswith("reported.mp4")


def test_master_run_returns_the_same_file_as_master(quiet_video, tmp_path):
    assert master.master(quiet_video, tmp_path / "a.mp4").exists()
    assert master.master_run(quiet_video, tmp_path / "b.mp4").path.exists()


def test_achieved_measures_a_real_file(quiet_video):
    measured = master.achieved(quiet_video)
    assert measured["integrated_lufs"] is not None
    assert measured["true_peak_dbtp"] is not None


def test_master_lowers_the_target_when_the_peak_will_not_hold(quiet_video, tmp_path, monkeypatch):
    """A mix that overshoots is retried 0.5 LU lower instead of being shipped."""
    peaks = iter([-0.4, -0.2, -1.2])
    targets: list[float] = []

    def fake_pass(source, destination, stats, target, tp):
        targets.append(target)
        destination.write_bytes(b"x")

    monkeypatch.setattr(master, "_run_pass", fake_pass)
    monkeypatch.setattr(
        master, "achieved", lambda path: {"integrated_lufs": -14.0, "true_peak_dbtp": next(peaks)}
    )
    report = master.master_run(quiet_video, tmp_path / "out.mp4")
    assert targets == [-14.0, -14.5, -15.0]
    assert report.attempts == 3
    assert report.target_lufs == pytest.approx(-15.0)


def test_master_gives_up_after_three_failed_attempts(quiet_video, tmp_path, monkeypatch):
    def fake_pass(source, destination, stats, target, tp):
        destination.write_bytes(b"x")

    monkeypatch.setattr(master, "_run_pass", fake_pass)
    monkeypatch.setattr(
        master, "achieved", lambda path: {"integrated_lufs": -14.0, "true_peak_dbtp": -0.1}
    )
    with pytest.raises(RuntimeError, match="true peak still"):
        master.master_run(quiet_video, tmp_path / "out.mp4")
